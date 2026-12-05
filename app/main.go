// X System Info — phần mềm xem thông tin hệ thống.
// Một tệp .exe duy nhất: máy chủ cục bộ (127.0.0.1) + giao diện HTML nhúng,
// mở trong cửa sổ riêng (Edge/Chrome chế độ app). Tự thoát khi đóng cửa sổ.
package main

import (
	"context"
	_ "embed"
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"os"
	"sort"
	"sync"
	"sync/atomic"
	"time"

	"github.com/shirou/gopsutil/v4/cpu"
	"github.com/shirou/gopsutil/v4/disk"
	"github.com/shirou/gopsutil/v4/host"
	"github.com/shirou/gopsutil/v4/mem"
	gnet "github.com/shirou/gopsutil/v4/net"
	"github.com/shirou/gopsutil/v4/process"
)

//go:embed web/index.html
var indexHTML []byte

const histLen = 90

type Static struct {
	Hostname  string  `json:"hostname"`
	OS        string  `json:"os"`
	Platform  string  `json:"platform"`
	Version   string  `json:"version"`
	Kernel    string  `json:"kernel"`
	Arch      string  `json:"arch"`
	Boot      uint64  `json:"boot"`
	CPUModel  string  `json:"cpuModel"`
	CPUVendor string  `json:"cpuVendor"`
	Cores     int     `json:"cores"`
	Threads   int     `json:"threads"`
	BaseMHz   float64 `json:"baseMhz"`
	GPUs      []GPU   `json:"gpus"`
	Board     string  `json:"board"`
}

type Part struct {
	Mount string  `json:"mount"`
	FS    string  `json:"fs"`
	Total uint64  `json:"total"`
	Used  uint64  `json:"used"`
	Pct   float64 `json:"pct"`
}

type Iface struct {
	Name string   `json:"name"`
	MAC  string   `json:"mac"`
	IPs  []string `json:"ips"`
	Sent uint64   `json:"sent"`
	Recv uint64   `json:"recv"`
}

type Proc struct {
	Name string `json:"name"`
	Mem  uint64 `json:"mem"`
}

type Live struct {
	T        int64     `json:"t"`
	CPU      float64   `json:"cpu"`
	Cores    []float64 `json:"cores"`
	MHz      float64   `json:"mhz"`
	MemTotal uint64    `json:"memTotal"`
	MemUsed  uint64    `json:"memUsed"`
	MemAvail uint64    `json:"memAvail"`
	MemPct   float64   `json:"memPct"`
	SwapTot  uint64    `json:"swapTotal"`
	SwapUsed uint64    `json:"swapUsed"`
	DiskR    float64   `json:"diskR"`
	DiskW    float64   `json:"diskW"`
	NetUp    float64   `json:"netUp"`
	NetDown  float64   `json:"netDown"`
	Uptime   uint64    `json:"uptime"`
	Procs    int       `json:"procs"`
	Parts    []Part    `json:"parts"`
	Ifaces   []Iface   `json:"ifaces"`
	Top      []Proc    `json:"top"`
}

type History struct {
	CPU, Mem, DiskR, DiskW, NetUp, NetDown []float64
}

type State struct {
	Static  Static  `json:"static"`
	Live    Live    `json:"live"`
	History History `json:"history"`
}

var (
	mu       sync.RWMutex
	static   Static
	live     Live
	hist     History
	lastPing atomic.Int64
	pinged   atomic.Bool
)

func push(s []float64, v float64) []float64 {
	s = append(s, v)
	if len(s) > histLen {
		s = s[len(s)-histLen:]
	}
	return s
}

func initStatic() {
	h, _ := host.Info()
	if h != nil {
		static.Hostname, static.OS, static.Platform = h.Hostname, h.OS, h.Platform
		static.Version, static.Kernel, static.Arch, static.Boot = h.PlatformVersion, h.KernelVersion, h.KernelArch, h.BootTime
	}
	if ci, err := cpu.Info(); err == nil && len(ci) > 0 {
		static.CPUModel, static.CPUVendor, static.BaseMHz = ci[0].ModelName, ci[0].VendorID, ci[0].Mhz
	}
	static.Cores, _ = cpu.Counts(false)
	static.Threads, _ = cpu.Counts(true)
	static.GPUs = detectGPUs()
	static.Board = detectBoard()
}

func sampler() {
	var prevR, prevW, prevS, prevRc uint64
	var prevT time.Time
	first := true
	tick := time.NewTicker(time.Second)
	n := 0
	var top []Proc
	for {
		pcts, _ := cpu.Percent(0, true)
		total := 0.0
		for _, p := range pcts {
			total += p
		}
		if len(pcts) > 0 {
			total /= float64(len(pcts))
		}
		vm, _ := mem.VirtualMemory()
		sw, _ := mem.SwapMemory()
		l := Live{T: time.Now().UnixMilli(), CPU: total, Cores: pcts}
		if fi, err := cpu.Info(); err == nil && len(fi) > 0 {
			l.MHz = fi[0].Mhz
		}
		if vm != nil {
			l.MemTotal, l.MemUsed, l.MemAvail, l.MemPct = vm.Total, vm.Used, vm.Available, vm.UsedPercent
		}
		if sw != nil {
			l.SwapTot, l.SwapUsed = sw.Total, sw.Used
		}
		l.Uptime, _ = host.Uptime()

		// ổ đĩa
		if parts, err := disk.Partitions(false); err == nil {
			seen := map[string]bool{}
			for _, p := range parts {
				if seen[p.Mountpoint] {
					continue
				}
				seen[p.Mountpoint] = true
				u, err := disk.Usage(p.Mountpoint)
				if err != nil || u.Total == 0 {
					continue
				}
				l.Parts = append(l.Parts, Part{p.Mountpoint, p.Fstype, u.Total, u.Used, u.UsedPercent})
			}
		}
		var rb, wb uint64
		if io, err := disk.IOCounters(); err == nil {
			for _, c := range io {
				rb += c.ReadBytes
				wb += c.WriteBytes
			}
		}
		// mạng
		var sent, recv uint64
		if io, err := gnet.IOCounters(true); err == nil {
			ifs, _ := gnet.Interfaces()
			meta := map[string]gnet.InterfaceStat{}
			for _, i := range ifs {
				meta[i.Name] = i
			}
			for _, c := range io {
				m := meta[c.Name]
				up := false
				for _, f := range m.Flags {
					if f == "up" {
						up = true
					}
				}
				if m.Flags != nil && (!up || hasFlag(m.Flags, "loopback")) {
					continue
				}
				if c.BytesSent+c.BytesRecv == 0 {
					continue
				}
				sent += c.BytesSent
				recv += c.BytesRecv
				var ips []string
				for _, a := range m.Addrs {
					ips = append(ips, a.Addr)
				}
				l.Ifaces = append(l.Ifaces, Iface{c.Name, m.HardwareAddr, ips, c.BytesSent, c.BytesRecv})
			}
		}
		now := time.Now()
		if !first {
			dt := now.Sub(prevT).Seconds()
			if dt > 0 {
				l.DiskR = float64(rb-prevR) / dt
				l.DiskW = float64(wb-prevW) / dt
				l.NetUp = float64(sent-prevS) / dt
				l.NetDown = float64(recv-prevRc) / dt
			}
		}
		prevR, prevW, prevS, prevRc, prevT, first = rb, wb, sent, recv, now, false

		// tiến trình (3 giây một lần)
		if n%3 == 0 {
			if ps, err := process.Processes(); err == nil {
				l.Procs = len(ps)
				agg := map[string]uint64{}
				for _, p := range ps {
					nm, err := p.Name()
					if err != nil {
						continue
					}
					if len(nm) > 40 {
						nm = nm[:40]
					}
					if mi, err := p.MemoryInfo(); err == nil && mi != nil {
						agg[nm] += mi.RSS
					}
				}
				top = top[:0]
				for k, v := range agg {
					top = append(top, Proc{k, v})
				}
				sort.Slice(top, func(i, j int) bool { return top[i].Mem > top[j].Mem })
				if len(top) > 6 {
					top = top[:6]
				}
			}
		} else {
			mu.RLock()
			l.Procs = live.Procs
			mu.RUnlock()
		}
		l.Top = append([]Proc(nil), top...)
		n++

		mu.Lock()
		live = l
		hist.CPU = push(hist.CPU, l.CPU)
		hist.Mem = push(hist.Mem, l.MemPct)
		hist.DiskR = push(hist.DiskR, l.DiskR)
		hist.DiskW = push(hist.DiskW, l.DiskW)
		hist.NetUp = push(hist.NetUp, l.NetUp)
		hist.NetDown = push(hist.NetDown, l.NetDown)
		mu.Unlock()
		<-tick.C
	}
}

func hasFlag(fl []string, f string) bool {
	for _, x := range fl {
		if x == f {
			return true
		}
	}
	return false
}

func main() {
	initStatic()
	go sampler()

	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	url := "http://" + ln.Addr().String() + "/"

	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		w.Write(indexHTML)
	})
	mux.HandleFunc("/api/state", func(w http.ResponseWriter, r *http.Request) {
		lastPing.Store(time.Now().UnixMilli())
		pinged.Store(true)
		mu.RLock()
		st := State{static, live, hist}
		b, _ := json.Marshal(st)
		mu.RUnlock()
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		w.Write(b)
	})
	srv := &http.Server{Handler: mux}
	go srv.Serve(ln)

	if runNative(url) {
		return
	}
	cmd, ok := openWindow(url)
	if !ok {
		fmt.Println("Mở trình duyệt tại:", url)
	}

	// Thoát khi cửa sổ đóng (ngừng gọi /api/state)
	start := time.Now()
	for {
		time.Sleep(time.Second)
		if pinged.Load() {
			if time.Since(time.UnixMilli(lastPing.Load())) > 6*time.Second {
				break
			}
		} else if time.Since(start) > 60*time.Second {
			break
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	srv.Shutdown(ctx)
	if cmd != nil && cmd.Process != nil {
		cmd.Process.Kill()
	}
}
