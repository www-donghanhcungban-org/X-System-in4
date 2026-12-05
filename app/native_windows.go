//go:build windows

package main

import (
	"os"
	"path/filepath"
	"runtime"
	"unsafe"

	"github.com/jchv/go-webview2"
	"golang.org/x/sys/windows"
)

func init() { runtime.LockOSThread() }

var (
	user32          = windows.NewLazySystemDLL("user32.dll")
	pGetWindowLong  = user32.NewProc("GetWindowLongPtrW")
	pSetWindowLong  = user32.NewProc("SetWindowLongPtrW")
	pSetWindowPos   = user32.NewProc("SetWindowPos")
	pGetWindowRect  = user32.NewProc("GetWindowRect")
	pReleaseCapture = user32.NewProc("ReleaseCapture")
	pSendMessage    = user32.NewProc("SendMessageW")
	pShowWindow     = user32.NewProc("ShowWindow")
	pIsZoomed       = user32.NewProc("IsZoomed")
)

type rect struct{ L, T, R, B int32 }

// runNative mở cửa sổ WebView2 không có thanh tiêu đề. Trả false nếu máy
// không có WebView2 (khi đó main dùng Edge/Chrome chế độ app).
func runNative(url string) (ran bool) {
	defer func() {
		if recover() != nil {
			ran = false
		}
	}()
	w := webview2.NewWithOptions(webview2.WebViewOptions{
		DataPath: filepath.Join(os.TempDir(), "xsysteminfo-webview2"),
		WindowOptions: webview2.WindowOptions{
			Title: "X System Info", Width: 1320, Height: 820, Center: true,
		},
	})
	if w == nil {
		return false
	}
	defer w.Destroy()
	hwnd := uintptr(w.Window())

	// bỏ thanh tiêu đề, giữ viền kéo giãn
	const (
		gwlStyle     = ^uintptr(15) // -16
		wsCaption    = 0xC00000
		wsThickFrame = 0x40000
		wsMinBox     = 0x20000
		wsMaxBox     = 0x10000
	)
	st, _, _ := pGetWindowLong.Call(hwnd, gwlStyle)
	st = (st &^ wsCaption) | wsThickFrame | wsMinBox | wsMaxBox
	pSetWindowLong.Call(hwnd, gwlStyle, st)
	pSetWindowPos.Call(hwnd, 0, 0, 0, 0, 0, 0x37) // FRAMECHANGED|NOMOVE|NOSIZE|NOZORDER|NOACTIVATE

	var saved rect
	compact := false

	w.Bind("winDrag", func() {
		pReleaseCapture.Call()
		pSendMessage.Call(hwnd, 0xA1, 2, 0) // WM_NCLBUTTONDOWN, HTCAPTION
	})
	w.Bind("winMin", func() { pShowWindow.Call(hwnd, 6) })
	w.Bind("winMax", func() {
		if z, _, _ := pIsZoomed.Call(hwnd); z != 0 {
			pShowWindow.Call(hwnd, 9)
		} else {
			pShowWindow.Call(hwnd, 3)
		}
	})
	w.Bind("winClose", func() { w.Terminate() })
	w.Bind("winTop", func(on bool) {
		h := ^uintptr(1) // HWND_NOTOPMOST (-2)
		if on {
			h = ^uintptr(0) // HWND_TOPMOST (-1)
		}
		pSetWindowPos.Call(hwnd, h, 0, 0, 0, 0, 0x13) // NOMOVE|NOSIZE|NOACTIVATE
	})
	// winCompact(bật, chiều cao điểm ảnh vật lý)
	w.Bind("winCompact", func(on bool, h int) {
		var r rect
		if on && !compact {
			pShowWindow.Call(hwnd, 9)
			pGetWindowRect.Call(hwnd, uintptr(unsafe.Pointer(&r)))
			saved = r
			compact = true
			pSetWindowPos.Call(hwnd, 0, uintptr(r.L), uintptr(r.T), uintptr(r.R-r.L), uintptr(h), 0x14)
		} else if !on && compact {
			compact = false
			pGetWindowRect.Call(hwnd, uintptr(unsafe.Pointer(&r)))
			pSetWindowPos.Call(hwnd, 0, uintptr(r.L), uintptr(r.T), uintptr(r.R-r.L), uintptr(saved.B-saved.T), 0x14)
		}
	})

	w.Navigate(url)
	w.Run()
	return true
}
