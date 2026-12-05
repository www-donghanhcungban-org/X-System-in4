package main

import (
	"strconv"
	"strings"
)

type GPU struct {
	Name   string `json:"name"`
	Driver string `json:"driver"`
	VRAM   uint64 `json:"vram"`
	Res    string `json:"res"`
}

func parseGPUs(s string) []GPU {
	var g []GPU
	for _, l := range strings.Split(s, "\n") {
		p := strings.Split(strings.TrimSpace(l), "|")
		if len(p) < 1 || p[0] == "" {
			continue
		}
		x := GPU{Name: p[0]}
		if len(p) > 3 {
			x.Driver = p[1]
			x.VRAM, _ = strconv.ParseUint(p[2], 10, 64)
			if p[3] != "x" {
				x.Res = p[3]
			}
		}
		g = append(g, x)
	}
	return g
}
