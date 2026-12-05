//go:build !windows

package main

import (
	"os/exec"
	"strings"
)

func detectGPUs() []GPU {
	out, err := exec.Command("sh", "-c", "lspci 2>/dev/null | grep -i -E 'vga|3d|display' | sed 's/^[^:]*: *//'").Output()
	if err != nil {
		return nil
	}
	var s []string
	for _, l := range strings.Split(strings.TrimSpace(string(out)), "\n") {
		if l != "" {
			s = append(s, l+"|||")
		}
	}
	return parseGPUs(strings.Join(s, "\n"))
}

func detectBoard() string {
	b, _ := exec.Command("sh", "-c", "cat /sys/devices/virtual/dmi/id/board_vendor /sys/devices/virtual/dmi/id/board_name 2>/dev/null | tr '\\n' ' '").Output()
	return strings.TrimSpace(string(b))
}

func openWindow(url string) (*exec.Cmd, bool) {
	for _, b := range []string{"chromium", "google-chrome", "microsoft-edge"} {
		if p, err := exec.LookPath(b); err == nil {
			c := exec.Command(p, "--app="+url, "--window-size=1320,820", "--no-sandbox")
			if c.Start() == nil {
				return c, true
			}
		}
	}
	if p, err := exec.LookPath("xdg-open"); err == nil {
		return nil, exec.Command(p, url).Start() == nil
	}
	return nil, false
}

func runNative(url string) bool { return false }
