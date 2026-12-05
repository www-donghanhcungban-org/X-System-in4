//go:build windows

package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
)

func hidden(c *exec.Cmd) *exec.Cmd {
	c.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
	return c
}

func ps(script string) string {
	out, err := hidden(exec.Command("powershell", "-NoProfile", "-NonInteractive", "-Command", script)).Output()
	if err != nil {
		return ""
	}
	return strings.TrimSpace(string(out))
}

func detectGPUs() []GPU {
	out := ps(`Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + '|' + $_.DriverVersion + '|' + $_.AdapterRAM + '|' + $_.CurrentHorizontalResolution + 'x' + $_.CurrentVerticalResolution }`)
	return parseGPUs(out)
}

func detectBoard() string {
	return ps(`$b=Get-CimInstance Win32_BaseBoard; $b.Manufacturer + ' ' + $b.Product`)
}

func openWindow(url string) (*exec.Cmd, bool) {
	pf := []string{os.Getenv("ProgramFiles(x86)"), os.Getenv("ProgramFiles"), os.Getenv("LocalAppData")}
	rel := []string{`Microsoft\Edge\Application\msedge.exe`, `Google\Chrome\Application\chrome.exe`}
	prof := filepath.Join(os.TempDir(), "xsysteminfo-profile")
	for _, r := range rel {
		for _, p := range pf {
			if p == "" {
				continue
			}
			exe := filepath.Join(p, r)
			if _, err := os.Stat(exe); err == nil {
				c := exec.Command(exe, "--app="+url, "--window-size=1320,820", "--user-data-dir="+prof, "--no-first-run", "--disable-extensions")
				if c.Start() == nil {
					return c, true
				}
			}
		}
	}
	c := hidden(exec.Command("rundll32", "url.dll,FileProtocolHandler", url))
	return nil, c.Start() == nil
}
