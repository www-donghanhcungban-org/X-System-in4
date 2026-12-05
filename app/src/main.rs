//! X System Info — xem thông tin hệ thống.
//! Thuần Rust, giao diện đồ họa gốc (egui/OpenGL). Không Electron, không WebView2.
#![cfg_attr(windows, windows_subsystem = "windows")]
mod sys;

use eframe::egui::{
    self, pos2, vec2, Align, Align2, Color32, CornerRadius, FontId, Layout, Mesh, Pos2, Rect, RichText, Sense, Shape,
    Stroke, StrokeKind, Ui, ViewportCommand,
};
use std::collections::VecDeque;
use std::sync::mpsc::{self, Receiver};

const HIST: usize = 90;

// ---- bảng màu ----
const BG: Color32 = Color32::from_rgb(7, 11, 22);
const TXT: Color32 = Color32::from_rgb(232, 237, 249);
const MUT: Color32 = Color32::from_rgb(139, 151, 181);
const CPU: Color32 = Color32::from_rgb(56, 189, 248);
const MEM: Color32 = Color32::from_rgb(167, 139, 250);
const DISK: Color32 = Color32::from_rgb(52, 211, 153);
const NET: Color32 = Color32::from_rgb(251, 191, 36);
const GPU: Color32 = Color32::from_rgb(244, 114, 182);
const SYS: Color32 = Color32::from_rgb(251, 146, 60);
const DISK_W: Color32 = Color32::from_rgb(96, 165, 250);
const NET_UP: Color32 = Color32::from_rgb(251, 113, 133);

fn panel() -> Color32 { Color32::from_white_alpha(12) }
fn line() -> Color32 { Color32::from_white_alpha(24) }
fn a(c: Color32, al: u8) -> Color32 { Color32::from_rgba_unmultiplied(c.r(), c.g(), c.b(), al) }

#[derive(Clone, Copy, PartialEq)]
enum Tab { Cpu, Mem, Disk, Net, Gpu, Sys }
const TABS: [(Tab, &str, Color32); 6] = [
    (Tab::Cpu, "CPU", CPU), (Tab::Mem, "Bộ nhớ", MEM), (Tab::Disk, "Ổ đĩa", DISK),
    (Tab::Net, "Mạng", NET), (Tab::Gpu, "Card đồ họa", GPU), (Tab::Sys, "Hệ thống", SYS),
];

#[derive(Default)]
struct Hist { cpu: VecDeque<f64>, mem: VecDeque<f64>, dr: VecDeque<f64>, dw: VecDeque<f64>, nu: VecDeque<f64>, nd: VecDeque<f64> }
fn push(q: &mut VecDeque<f64>, v: f64) { q.push_back(v); while q.len() > HIST { q.pop_front(); } }

// ---- định dạng ----
fn fb(b: u64, d: usize) -> String {
    if b == 0 { return "0 B".into(); }
    let u = ["B", "KB", "MB", "GB", "TB"];
    let i = ((b as f64).ln() / 1024f64.ln()).floor().clamp(0.0, 4.0) as usize;
    let v = b as f64 / 1024f64.powi(i as i32);
    if i == 0 { format!("{} B", b) } else { format!("{:.*} {}", d, v, u[i]) }
}
fn fr(b: f64) -> String { format!("{}/s", fb(b as u64, 1)) }
fn ft(s: u64) -> String {
    let (d, h, m) = (s / 86400, s % 86400 / 3600, s % 3600 / 60);
    format!("{}{:02}:{:02}:{:02}", if d > 0 { format!("{}n ", d) } else { String::new() }, h, m, s % 60)
}

struct App {
    rx: Receiver<sys::Sample>,
    cur: Option<sys::Sample>,
    h: Hist,
    sel: Tab,
    compact: bool,
    top: bool,
    saved_h: Option<f32>,
}

impl App {
    fn new(cc: &eframe::CreationContext<'_>) -> Self {
        setup_fonts(&cc.egui_ctx);
        let mut v = egui::Visuals::dark();
        v.panel_fill = BG;
        v.window_fill = BG;
        v.override_text_color = Some(TXT);
        v.widgets.noninteractive.bg_stroke = Stroke::new(1.0_f32, line());
        cc.egui_ctx.set_visuals(v);
        let (tx, rx) = mpsc::channel();
        let ctx = cc.egui_ctx.clone();
        std::thread::spawn(move || {
            let mut s = sys::Sampler::new();
            loop {
                if tx.send(s.sample()).is_err() { break; }
                ctx.request_repaint();
            }
        });
        App { rx, cur: None, h: Hist::default(), sel: Tab::Cpu, compact: false, top: false, saved_h: None }
    }

    fn ingest(&mut self) {
        while let Ok(s) = self.rx.try_recv() {
            push(&mut self.h.cpu, s.live.cpu);
            push(&mut self.h.mem, s.live.mem_pct);
            push(&mut self.h.dr, s.live.disk_r);
            push(&mut self.h.dw, s.live.disk_w);
            push(&mut self.h.nu, s.live.net_up);
            push(&mut self.h.nd, s.live.net_down);
            self.cur = Some(s);
        }
    }
}

fn setup_fonts(ctx: &egui::Context) {
    // Segoe UI (Windows) hỗ trợ đầy đủ tiếng Việt; không có thì dùng font tích hợp.
    let mut fonts = egui::FontDefinitions::default();
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] {
        if let Ok(b) = std::fs::read(p) {
            fonts.font_data.insert("ui".into(), std::sync::Arc::new(egui::FontData::from_owned(b)));
            fonts.families.get_mut(&egui::FontFamily::Proportional).unwrap().insert(0, "ui".into());
            break;
        }
    }
    ctx.set_fonts(fonts);
}

// ---- vẽ biểu đồ ----
struct Series<'a> { d: &'a VecDeque<f64>, c: Color32 }

fn chart(ui: &Ui, rect: Rect, series: &[Series], max: Option<f64>, grid: bool, lw: f32) {
    let p = ui.painter_at(rect);
    let max = max.unwrap_or_else(|| series.iter().flat_map(|s| s.d.iter().copied()).fold(1.0, f64::max) * 1.15);
    if grid {
        for i in 1..5 {
            let y = rect.top() + rect.height() * i as f32 / 5.0;
            p.line_segment([pos2(rect.left(), y), pos2(rect.right(), y)], Stroke::new(1.0_f32, Color32::from_white_alpha(14)));
        }
        for i in 1..10 {
            let x = rect.left() + rect.width() * i as f32 / 10.0;
            p.line_segment([pos2(x, rect.top()), pos2(x, rect.bottom())], Stroke::new(1.0_f32, Color32::from_white_alpha(14)));
        }
    }
    for s in series {
        let n = s.d.len();
        if n < 2 { continue; }
        let off = HIST - n;
        let pts: Vec<Pos2> = s.d.iter().enumerate().map(|(i, v)| {
            let x = rect.left() + (off + i) as f32 / (HIST - 1) as f32 * rect.width();
            let y = rect.bottom() - (*v / max).min(1.0) as f32 * (rect.height() - 6.0) - 3.0;
            pos2(x, y)
        }).collect();
        let mut m = Mesh::default();
        for (i, q) in pts.iter().enumerate() {
            m.colored_vertex(*q, a(s.c, 100));
            m.colored_vertex(pos2(q.x, rect.bottom()), a(s.c, 6));
            if i > 0 {
                let k = (i * 2) as u32;
                m.add_triangle(k - 2, k - 1, k);
                m.add_triangle(k - 1, k + 1, k);
            }
        }
        p.add(Shape::mesh(m));
        if grid { p.add(Shape::line(pts.clone(), Stroke::new(lw + 5.0, a(s.c, 28)))); }
        p.add(Shape::line(pts, Stroke::new(lw, s.c)));
    }
}

fn card<R>(ui: &mut Ui, w: impl FnOnce(&mut Ui) -> R) -> R {
    egui::Frame::new()
        .fill(panel()).stroke(Stroke::new(1.0_f32, line())).corner_radius(CornerRadius::same(20))
        .inner_margin(egui::Margin::symmetric(22, 18))
        .show(ui, w).inner
}

fn bar(ui: &mut Ui, pct: f64, c: Color32) {
    let (r, _) = ui.allocate_exact_size(vec2(ui.available_width(), 7.0), Sense::hover());
    ui.painter().rect_filled(r, 4, Color32::from_white_alpha(20));
    let f = Rect::from_min_size(r.min, vec2(r.width() * (pct / 100.0).clamp(0.0, 1.0) as f32, r.height()));
    ui.painter().rect_filled(f, 4, c);
}

fn row(ui: &mut Ui, l: &str, r: &str, pct: f64, c: Color32) {
    ui.horizontal(|ui| {
        ui.label(RichText::new(l).size(13.0));
        ui.with_layout(Layout::right_to_left(Align::Center), |ui| ui.label(RichText::new(r).size(12.5).color(MUT)));
    });
    bar(ui, pct, c);
    ui.add_space(8.0);
}

fn kv(ui: &mut Ui, k: &str, v: &str) {
    ui.horizontal(|ui| {
        ui.label(RichText::new(k).size(13.0).color(MUT));
        ui.with_layout(Layout::right_to_left(Align::Center), |ui| ui.label(RichText::new(v).size(13.0)));
    });
    ui.add_space(3.0);
}

fn stat(ui: &mut Ui, l: &str, v: &str) {
    ui.vertical(|ui| {
        ui.label(RichText::new(l.to_uppercase()).size(11.0).color(MUT));
        ui.label(RichText::new(v).size(19.0).strong());
    });
}

impl eframe::App for App {
    fn update(&mut self, ctx: &egui::Context, _f: &mut eframe::Frame) {
        self.ingest();
        ctx.request_repaint_after(std::time::Duration::from_millis(500));
        handle_resize_edges(ctx);

        let h_win = ctx.screen_rect().height();
        let compact = self.compact || h_win < 330.0;

        // ===== Thanh đầu (kéo được thay cho thanh tiêu đề) =====
        egui::TopBottomPanel::top("hd").frame(egui::Frame::new().fill(BG).inner_margin(egui::Margin::symmetric(20, 12)))
            .show(ctx, |ui| {
                let r = ui.max_rect();
                let resp = ui.interact(r, ui.id().with("drag"), Sense::click_and_drag());
                if resp.drag_started() { ctx.send_viewport_cmd(ViewportCommand::StartDrag); }
                if resp.double_clicked() {
                    let m = ctx.input(|i| i.viewport().maximized.unwrap_or(false));
                    ctx.send_viewport_cmd(ViewportCommand::Maximized(!m));
                }
                ui.horizontal(|ui| {
                    let (lr, _) = ui.allocate_exact_size(vec2(40.0, 40.0), Sense::hover());
                    ui.painter().rect_filled(lr, 12, Color32::from_rgb(99, 130, 241));
                    ui.painter().text(lr.center(), Align2::CENTER_CENTER, "X", FontId::proportional(21.0), Color32::WHITE);
                    ui.vertical(|ui| {
                        ui.label(RichText::new("X System Info").size(18.0).strong());
                        if !compact {
                            if let Some(s) = &self.cur {
                                ui.label(RichText::new(format!("{} · {} {} · {}", s.st.hostname, s.st.platform, s.st.version, s.st.cpu_model)).size(12.5).color(MUT));
                            } else { ui.label(RichText::new("Đang tải thông tin…").size(12.5).color(MUT)); }
                        }
                    });
                    ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                        let btn = |ui: &mut Ui, t: &str, on: bool, tip: &str| {
                            let (r, rs) = ui.allocate_exact_size(vec2(34.0, 34.0), Sense::click());
                            let bg = if on { a(CPU, 70) } else if rs.hovered() { Color32::from_white_alpha(36) } else { panel() };
                            ui.painter().rect(r, 10, bg, Stroke::new(1.0_f32, if on { CPU } else { line() }), StrokeKind::Inside);
                            ui.painter().text(r.center(), Align2::CENTER_CENTER, t, FontId::proportional(14.0), TXT);
                            rs.on_hover_text(tip)
                        };
                        if btn(ui, "✕", false, "Đóng").clicked() { ctx.send_viewport_cmd(ViewportCommand::Close); }
                        if btn(ui, "▢", false, "Phóng to / khôi phục").clicked() {
                            let m = ctx.input(|i| i.viewport().maximized.unwrap_or(false));
                            ctx.send_viewport_cmd(ViewportCommand::Maximized(!m));
                        }
                        if btn(ui, "–", false, "Thu nhỏ xuống thanh tác vụ").clicked() { ctx.send_viewport_cmd(ViewportCommand::Minimized(true)); }
                        if btn(ui, "▭", self.compact, "Thu gọn / mở rộng").clicked() {
                            self.compact = !self.compact;
                            ctx.send_viewport_cmd(ViewportCommand::Maximized(false));
                            let w = ctx.screen_rect().width();
                            if self.compact {
                                self.saved_h = Some(ctx.screen_rect().height());
                                ctx.send_viewport_cmd(ViewportCommand::InnerSize(vec2(w, 215.0)));
                            } else {
                                ctx.send_viewport_cmd(ViewportCommand::InnerSize(vec2(w, self.saved_h.take().unwrap_or(820.0).max(500.0))));
                            }
                        }
                        if btn(ui, "📌", self.top, "Luôn ở trên cùng").clicked() {
                            self.top = !self.top;
                            ctx.send_viewport_cmd(ViewportCommand::WindowLevel(if self.top { egui::WindowLevel::AlwaysOnTop } else { egui::WindowLevel::Normal }));
                        }
                        if !compact {
                            if let Some(s) = &self.cur {
                                let chip = |ui: &mut Ui, t: String| {
                                    egui::Frame::new().fill(panel()).stroke(Stroke::new(1.0_f32, line())).corner_radius(CornerRadius::same(20))
                                        .inner_margin(egui::Margin::symmetric(14, 7))
                                        .show(ui, |ui| ui.label(RichText::new(t).size(12.5).strong()));
                                };
                                chip(ui, format!("Chạy {}", ft(s.live.uptime)));
                            }
                        }
                    });
                });
            });

        // ===== Các ô ngang phía dưới =====
        egui::TopBottomPanel::bottom("tiles").frame(egui::Frame::new().fill(BG).inner_margin(egui::Margin { left: 20, right: 20, top: 6, bottom: 14 }))
            .show(ctx, |ui| {
                let Some(s) = &self.cur else { return };
                let gap = 12.0;
                let w = ((ui.available_width() - gap * 5.0) / 6.0).max(170.0);
                egui::ScrollArea::horizontal().auto_shrink([false, true]).show(ui, |ui| {
                    ui.horizontal(|ui| {
                        ui.spacing_mut().item_spacing.x = gap;
                        for (t, name, c) in TABS {
                            let (r, resp) = ui.allocate_exact_size(vec2(w, if compact { 120.0 } else { 118.0 }), Sense::click());
                            if resp.clicked() && !compact { self.sel = t; }
                            let on = self.sel == t && !compact;
                            let bg = if on { a(c, 32) } else if resp.hovered() && !compact { Color32::from_white_alpha(20) } else { panel() };
                            ui.painter().rect(r, 18, bg, Stroke::new(1.0_f32, if on { c } else { line() }), StrokeKind::Inside);
                            let (v, d) = tile_text(t, s);
                            let p = ui.painter();
                            p.rect_filled(Rect::from_min_size(r.min + vec2(14.0, 17.0), vec2(9.0, 9.0)), 3, c);
                            p.text(r.min + vec2(30.0, 21.0), Align2::LEFT_CENTER, name, FontId::proportional(12.5), MUT);
                            p.text(r.min + vec2(14.0, 46.0), Align2::LEFT_CENTER, v, FontId::proportional(22.0), TXT);
                            p.text(r.min + vec2(14.0, 68.0), Align2::LEFT_CENTER, d, FontId::proportional(11.5), MUT);
                            let sp = Rect::from_min_max(pos2(r.left() + 12.0, r.bottom() - 36.0), pos2(r.right() - 12.0, r.bottom() - 10.0));
                            let ser = tile_series(t, &self.h);
                            chart(ui, sp, &ser, tile_max(t), false, 1.6);
                        }
                    });
                });
            });

        // ===== Vùng chính =====
        if compact { egui::CentralPanel::default().frame(egui::Frame::new().fill(BG)).show(ctx, |_| {}); return; }
        egui::CentralPanel::default().frame(egui::Frame::new().fill(BG).inner_margin(egui::Margin::symmetric(20, 6))).show(ctx, |ui| {
            let Some(s) = &self.cur else { return };
            let sel = self.sel;
            let ac = TABS.iter().find(|t| t.0 == sel).unwrap().2;
            let v = build_view(sel, s, &self.h);
            let total = ui.available_size();
            let right_w = (total.x * 0.36).clamp(300.0, 480.0);
            ui.horizontal_top(|ui| {
                ui.spacing_mut().item_spacing.x = 16.0;
                // trái: biểu đồ
                ui.allocate_ui_with_layout(vec2(total.x - right_w - 16.0, total.y), Layout::top_down(Align::Min), |ui| {
                    card(ui, |ui| {
                        ui.set_min_height(total.y - 38.0);
                        ui.set_width(ui.available_width());
                        ui.horizontal(|ui| {
                            ui.vertical(|ui| {
                                ui.label(RichText::new(v.title).size(30.0).strong());
                                ui.label(RichText::new(&v.sub).size(13.0).color(MUT));
                            });
                            ui.with_layout(Layout::right_to_left(Align::Center), |ui| ui.label(RichText::new(&v.big).size(42.0).color(ac)));
                        });
                        ui.add_space(8.0);
                        let ch = (ui.available_height() - if sel == Tab::Cpu { 120.0 } else { 34.0 }).max(80.0);
                        let (r, _) = ui.allocate_exact_size(vec2(ui.available_width(), ch), Sense::hover());
                        ui.painter().rect(r, 14, Color32::from_black_alpha(70), Stroke::new(1.0_f32, line()), StrokeKind::Inside);
                        chart(ui, r.shrink(1.0), &v.series(&self.h, sel), v.max, true, 2.2);
                        ui.add_space(4.0);
                        ui.horizontal(|ui| {
                            for (n, c) in &v.legend { ui.label(RichText::new("■").size(12.0).color(*c)); ui.label(RichText::new(*n).size(12.0).color(MUT)); ui.add_space(8.0); }
                            ui.with_layout(Layout::right_to_left(Align::Center), |ui| ui.label(RichText::new("90 giây gần nhất").size(12.0).color(MUT)));
                        });
                        if sel == Tab::Cpu {
                            ui.add_space(8.0);
                            let n = s.live.cores.len().max(1);
                            let cw = 56.0;
                            let per = ((ui.available_width() / (cw + 6.0)) as usize).max(1);
                            for chunk in s.live.cores.chunks(per).take(((n + per - 1) / per).min(3)) {
                                ui.horizontal(|ui| {
                                    ui.spacing_mut().item_spacing.x = 6.0;
                                    for c in chunk {
                                        let (r, _) = ui.allocate_exact_size(vec2(cw, 32.0), Sense::hover());
                                        let p = ui.painter();
                                        p.rect(r, 8, Color32::from_black_alpha(60), Stroke::new(1.0_f32, line()), StrokeKind::Inside);
                                        let fh = r.height() * (*c as f32 / 100.0).clamp(0.0, 1.0);
                                        p.rect_filled(Rect::from_min_max(pos2(r.left() + 1.0, r.bottom() - fh), pos2(r.right() - 1.0, r.bottom() - 1.0)), 6, a(ac, 110));
                                        p.text(r.center(), Align2::CENTER_CENTER, format!("{:.0}%", c), FontId::proportional(11.0), TXT);
                                    }
                                });
                                ui.add_space(4.0);
                            }
                        }
                    });
                });
                // phải: thông số + danh sách
                ui.allocate_ui_with_layout(vec2(right_w - 8.0, total.y), Layout::top_down(Align::Min), |ui| {
                    card(ui, |ui| {
                        ui.set_width(ui.available_width());
                        egui::Grid::new("st").num_columns(2).min_col_width((ui.available_width() - 20.0) / 2.0).spacing([20.0, 14.0]).show(ui, |ui| {
                            for (i, (l, val)) in v.stats.iter().enumerate() {
                                stat(ui, l, val);
                                if i % 2 == 1 { ui.end_row(); }
                            }
                        });
                    });
                    ui.add_space(16.0);
                    card(ui, |ui| {
                        ui.set_width(ui.available_width());
                        ui.set_min_height((ui.available_height() - 22.0).max(120.0));
                        ui.label(RichText::new(v.list_title.to_uppercase()).size(11.5).color(MUT));
                        ui.add_space(10.0);
                        egui::ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
                            for it in &v.list {
                                match it { Item::Row(l, r, p) => row(ui, l, r, *p, ac), Item::Kv(k, val) => kv(ui, k, val) }
                            }
                        });
                    });
                });
            });
        });
    }
}

// ---- dữ liệu từng tab ----
enum Item { Row(String, String, f64), Kv(String, String) }
struct View {
    title: &'static str, sub: String, big: String, max: Option<f64>,
    legend: Vec<(&'static str, Color32)>, stats: Vec<(&'static str, String)>,
    list_title: &'static str, list: Vec<Item>,
}
impl View {
    fn series<'a>(&self, h: &'a Hist, t: Tab) -> Vec<Series<'a>> {
        match t {
            Tab::Cpu => vec![Series { d: &h.cpu, c: CPU }],
            Tab::Mem => vec![Series { d: &h.mem, c: MEM }],
            Tab::Disk => vec![Series { d: &h.dr, c: DISK }, Series { d: &h.dw, c: DISK_W }],
            Tab::Net => vec![Series { d: &h.nd, c: NET }, Series { d: &h.nu, c: NET_UP }],
            Tab::Gpu => vec![],
            Tab::Sys => vec![Series { d: &h.cpu, c: CPU }, Series { d: &h.mem, c: MEM }],
        }
    }
}

fn tile_series(t: Tab, h: &Hist) -> Vec<Series<'_>> {
    match t {
        Tab::Sys => vec![Series { d: &h.cpu, c: SYS }],
        Tab::Gpu => vec![],
        _ => View { title: "", sub: String::new(), big: String::new(), max: None, legend: vec![], stats: vec![], list_title: "", list: vec![] }.series(h, t),
    }
}
fn tile_max(t: Tab) -> Option<f64> { matches!(t, Tab::Cpu | Tab::Mem | Tab::Sys).then_some(100.0) }

fn tile_text(t: Tab, s: &sys::Sample) -> (String, String) {
    let l = &s.live;
    match t {
        Tab::Cpu => (format!("{:.0}%", l.cpu), format!("{:.2} GHz · {} luồng", l.mhz / 1000.0, s.st.threads)),
        Tab::Mem => (fb(l.mem_used, 1), format!("{:.0}% của {}", l.mem_pct, fb(l.mem_total, 1))),
        Tab::Disk => {
            let (u, t) = l.parts.iter().fold((0, 0), |a, p| (a.0 + p.used, a.1 + p.total));
            (fr(l.disk_r + l.disk_w), format!("{} / {} đã dùng", fb(u, 0), fb(t, 0)))
        }
        Tab::Net => (format!("↓ {}", fb(l.net_down as u64, 0)), format!("↑ {}", fr(l.net_up))),
        Tab::Gpu => match s.st.gpus.first() {
            Some(g) => (if g.vram > 0 { fb(g.vram, 0) } else { "GPU".into() }, g.name.clone()),
            None => ("—".into(), "Không phát hiện".into()),
        },
        Tab::Sys => (s.st.hostname.clone(), format!("{} {}", s.st.platform, s.st.version)),
    }
}

fn build_view(t: Tab, s: &sys::Sample, _h: &Hist) -> View {
    let (st, l) = (&s.st, &s.live);
    let top = || l.top.iter().map(|p| Item::Row(p.name.clone(), fb(p.mem, 1), p.mem as f64 / l.top.first().map(|x| x.mem.max(1)).unwrap_or(1) as f64 * 100.0)).collect::<Vec<_>>();
    match t {
        Tab::Cpu => View {
            title: "CPU", sub: st.cpu_model.clone(), big: format!("{:.0}%", l.cpu), max: Some(100.0),
            legend: vec![("Mức sử dụng", CPU)],
            stats: vec![("Mức dùng", format!("{:.1} %", l.cpu)), ("Tốc độ", format!("{:.2} GHz", l.mhz / 1000.0)), ("Nhân", st.cores.to_string()),
                ("Luồng", st.threads.to_string()), ("Tiến trình", l.procs.to_string()), ("Hãng", st.cpu_vendor.clone())],
            list_title: "Tiến trình dùng nhiều RAM nhất", list: top(),
        },
        Tab::Mem => View {
            title: "Bộ nhớ", sub: format!("{} RAM · swap {}", fb(l.mem_total, 1), fb(l.swap_total, 1)), big: format!("{:.0}%", l.mem_pct), max: Some(100.0),
            legend: vec![("Đã sử dụng", MEM)],
            stats: vec![("Đang dùng", fb(l.mem_used, 1)), ("Khả dụng", fb(l.mem_avail, 1)), ("Tổng cộng", fb(l.mem_total, 1)),
                ("Swap/Page", format!("{} / {}", fb(l.swap_used, 1), fb(l.swap_total, 1)))],
            list_title: "Tiến trình dùng nhiều RAM nhất", list: top(),
        },
        Tab::Disk => {
            let (u, tt) = l.parts.iter().fold((0, 0), |a, p| (a.0 + p.used, a.1 + p.total));
            View {
                title: "Ổ đĩa", sub: format!("{} phân vùng · {} / {}", l.parts.len(), fb(u, 1), fb(tt, 1)), big: fr(l.disk_r + l.disk_w), max: None,
                legend: vec![("Đọc", DISK), ("Ghi", DISK_W)],
                stats: vec![("Đọc", fr(l.disk_r)), ("Ghi", fr(l.disk_w)), ("Đã dùng", fb(u, 1)), ("Dung lượng", fb(tt, 1))],
                list_title: "Phân vùng",
                list: l.parts.iter().map(|p| Item::Row(format!("{}  {}", p.mount, p.fs), format!("{} / {}", fb(p.used, 1), fb(p.total, 1)), p.pct)).collect(),
            }
        }
        Tab::Net => {
            let (se, rc) = l.ifaces.iter().fold((0, 0), |a, i| (a.0 + i.sent, a.1 + i.recv));
            View {
                title: "Mạng", sub: format!("{} giao diện đang hoạt động", l.ifaces.len()), big: format!("↓ {}", fr(l.net_down)), max: None,
                legend: vec![("Tải xuống", NET), ("Tải lên", NET_UP)],
                stats: vec![("Tải xuống", fr(l.net_down)), ("Tải lên", fr(l.net_up)), ("Tổng nhận", fb(rc, 1)), ("Tổng gửi", fb(se, 1))],
                list_title: "Giao diện mạng",
                list: l.ifaces.iter().flat_map(|i| [
                    Item::Kv(i.name.clone(), format!("↓ {}  ↑ {}", fb(i.recv, 1), fb(i.sent, 1))),
                    Item::Kv(i.mac.clone(), i.ips.iter().take(2).cloned().collect::<Vec<_>>().join(" · ")),
                ]).collect(),
            }
        }
        Tab::Gpu => {
            let g = st.gpus.first();
            View {
                title: "Card đồ họa", sub: g.map(|g| g.name.clone()).unwrap_or_else(|| "Không phát hiện".into()), big: format!("{} GPU", st.gpus.len()), max: None,
                legend: vec![],
                stats: match g {
                    Some(g) => vec![("Tên", g.name.clone()), ("Driver", if g.driver.is_empty() { "—".into() } else { g.driver.clone() }),
                        ("VRAM", if g.vram > 0 { fb(g.vram, 0) } else { "—".into() }), ("Độ phân giải", if g.res.is_empty() { "—".into() } else { g.res.clone() })],
                    None => vec![("Trạng thái", "Không có dữ liệu".into())],
                },
                list_title: "Danh sách GPU",
                list: st.gpus.iter().map(|g| Item::Kv(g.name.clone(), if g.vram > 0 { fb(g.vram, 0) } else { String::new() })).collect(),
            }
        }
        Tab::Sys => View {
            title: "Hệ thống", sub: format!("{} {}", st.platform, st.version), big: st.os.clone(), max: Some(100.0),
            legend: vec![("CPU", CPU), ("Bộ nhớ", MEM)],
            stats: vec![("Tên máy", st.hostname.clone()), ("Kiến trúc", st.arch.clone()), ("Hệ điều hành", st.os.clone()), ("Khởi động", fmt_boot(st.boot))],
            list_title: "Chi tiết",
            list: vec![
                Item::Kv("Nền tảng".into(), st.platform.clone()), Item::Kv("Phiên bản".into(), st.version.clone()),
                Item::Kv("Kernel / Build".into(), st.kernel.clone()), Item::Kv("Bo mạch chủ".into(), if st.board.is_empty() { "—".into() } else { st.board.clone() }),
                Item::Kv("Bộ xử lý".into(), st.cpu_model.clone()), Item::Kv("Nhân / Luồng".into(), format!("{} / {}", st.cores, st.threads)),
                Item::Kv("RAM".into(), fb(l.mem_total, 1)),
            ],
        },
    }
}

fn fmt_boot(ts: u64) -> String {
    // ngày giờ UTC → hiển thị dạng dd/mm/yyyy hh:mm (không kéo thêm thư viện thời gian)
    let days = (ts / 86400) as i64;
    let (y, m, d) = civil(days);
    format!("{:02}/{:02}/{} {:02}:{:02} UTC", d, m, y, ts % 86400 / 3600, ts % 3600 / 60)
}
fn civil(z: i64) -> (i64, u32, u32) {
    let z = z + 719468;
    let era = z.div_euclid(146097);
    let doe = z.rem_euclid(146097);
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = (doy - (153 * mp + 2) / 5 + 1) as u32;
    let m = if mp < 10 { mp + 3 } else { mp - 9 } as u32;
    (yoe + era * 400 + if m <= 2 { 1 } else { 0 }, m, d)
}

// ---- kéo giãn cửa sổ ở viền (vì không có thanh tiêu đề) ----
fn handle_resize_edges(ctx: &egui::Context) {
    use egui::{CursorIcon as C, ResizeDirection as D};
    if ctx.input(|i| i.viewport().maximized.unwrap_or(false)) { return; }
    let r = ctx.screen_rect();
    let Some(p) = ctx.input(|i| i.pointer.hover_pos()) else { return };
    let m = 6.0;
    let (l, rt, t, b) = (p.x < r.left() + m, p.x > r.right() - m, p.y < r.top() + m, p.y > r.bottom() - m);
    let (dir, cur) = match (l, rt, t, b) {
        (true, _, true, _) => (D::NorthWest, C::ResizeNwSe), (_, true, true, _) => (D::NorthEast, C::ResizeNeSw),
        (true, _, _, true) => (D::SouthWest, C::ResizeNeSw), (_, true, _, true) => (D::SouthEast, C::ResizeNwSe),
        (true, ..) => (D::West, C::ResizeHorizontal), (_, true, ..) => (D::East, C::ResizeHorizontal),
        (_, _, true, _) => (D::North, C::ResizeVertical), (.., true) => (D::South, C::ResizeVertical),
        _ => return,
    };
    ctx.set_cursor_icon(cur);
    if ctx.input(|i| i.pointer.primary_pressed()) { ctx.send_viewport_cmd(ViewportCommand::BeginResize(dir)); }
}

fn main() -> eframe::Result {
    // chế độ kiểm thử: in một mẫu JSON rồi thoát
    if std::env::args().any(|a| a == "--json") {
        let mut s = sys::Sampler::new();
        s.sample();
        println!("{}", serde_json::to_string(&s.sample()).unwrap());
        return Ok(());
    }
    let opts = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_title("X System Info")
            .with_inner_size([1320.0, 820.0])
            .with_min_inner_size([560.0, 150.0])
            .with_decorations(false),
        ..Default::default()
    };
    eframe::run_native("X System Info", opts, Box::new(|cc| Ok(Box::new(App::new(cc)))))
}
