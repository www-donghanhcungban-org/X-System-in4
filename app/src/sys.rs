//! Thu thập số liệu hệ thống (mỗi giây một mẫu).
use serde::Serialize;
use std::collections::HashMap;
use std::time::Instant;
use sysinfo::{Disks, Networks, ProcessRefreshKind, ProcessesToUpdate, System, MINIMUM_CPU_UPDATE_INTERVAL};

#[derive(Serialize, Clone, Default)]
pub struct Gpu { pub name: String, pub driver: String, pub vram: u64, pub res: String }

#[derive(Serialize, Clone, Default)]
pub struct Static {
    pub hostname: String, pub os: String, pub platform: String, pub version: String,
    pub kernel: String, pub arch: String, pub boot: u64,
    #[serde(rename = "cpuModel")] pub cpu_model: String,
    #[serde(rename = "cpuVendor")] pub cpu_vendor: String,
    pub cores: usize, pub threads: usize, pub gpus: Vec<Gpu>, pub board: String,
}

#[derive(Serialize)] pub struct Part { pub mount: String, pub fs: String, pub total: u64, pub used: u64, pub pct: f64 }
#[derive(Serialize)] pub struct Iface { pub name: String, pub mac: String, pub ips: Vec<String>, pub sent: u64, pub recv: u64 }
#[derive(Serialize)] pub struct Proc { pub name: String, pub mem: u64 }

#[derive(Serialize)]
pub struct Live {
    pub cpu: f64, pub cores: Vec<f64>, pub mhz: f64,
    #[serde(rename = "memTotal")] pub mem_total: u64, #[serde(rename = "memUsed")] pub mem_used: u64,
    #[serde(rename = "memAvail")] pub mem_avail: u64, #[serde(rename = "memPct")] pub mem_pct: f64,
    #[serde(rename = "swapTotal")] pub swap_total: u64, #[serde(rename = "swapUsed")] pub swap_used: u64,
    #[serde(rename = "diskR")] pub disk_r: f64, #[serde(rename = "diskW")] pub disk_w: f64,
    #[serde(rename = "netUp")] pub net_up: f64, #[serde(rename = "netDown")] pub net_down: f64,
    pub uptime: u64, pub procs: usize, pub parts: Vec<Part>, pub ifaces: Vec<Iface>, pub top: Vec<Proc>,
}

#[derive(Serialize)]
pub struct Sample { #[serde(rename = "static")] pub st: Static, pub live: Live }

pub struct Sampler {
    sys: System, nets: Networks, st: Static,
    last: Instant, prev_net: (u64, u64), prev_disk: HashMap<u32, (u64, u64)>, first: bool,
}

#[cfg(windows)]
fn run_ps(script: &str) -> String {
    use std::os::windows::process::CommandExt;
    std::process::Command::new("powershell")
        .args(["-NoProfile", "-NonInteractive", "-Command", script])
        .creation_flags(0x0800_0000)
        .output().map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string()).unwrap_or_default()
}
#[cfg(not(windows))]
fn run_ps(_: &str) -> String { String::new() }

fn detect_gpus() -> Vec<Gpu> {
    let out = if cfg!(windows) {
        run_ps("Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + '|' + $_.DriverVersion + '|' + $_.AdapterRAM + '|' + $_.CurrentHorizontalResolution + 'x' + $_.CurrentVerticalResolution }")
    } else { String::new() };
    out.lines().filter_map(|l| {
        let p: Vec<&str> = l.trim().split('|').collect();
        if p[0].is_empty() { return None; }
        Some(Gpu {
            name: p[0].into(),
            driver: p.get(1).unwrap_or(&"").to_string(),
            vram: p.get(2).and_then(|v| v.parse().ok()).unwrap_or(0),
            res: p.get(3).filter(|r| **r != "x").unwrap_or(&"").to_string(),
        })
    }).collect()
}

fn detect_board() -> String {
    if cfg!(windows) { run_ps("$b=Get-CimInstance Win32_BaseBoard; $b.Manufacturer + ' ' + $b.Product") } else { String::new() }
}

impl Sampler {
    pub fn new() -> Self {
        let mut sys = System::new();
        sys.refresh_cpu_all();
        sys.refresh_memory();
        let cpus = sys.cpus();
        let st = Static {
            hostname: System::host_name().unwrap_or_default(),
            os: System::distribution_id(),
            platform: System::name().unwrap_or_default(),
            version: System::os_version().unwrap_or_default(),
            kernel: System::kernel_version().unwrap_or_default(),
            arch: System::cpu_arch(),
            boot: System::boot_time(),
            cpu_model: cpus.first().map(|c| c.brand().trim().to_string()).unwrap_or_default(),
            cpu_vendor: cpus.first().map(|c| c.vendor_id().to_string()).unwrap_or_default(),
            cores: System::physical_core_count().unwrap_or(cpus.len()),
            threads: cpus.len(),
            gpus: detect_gpus(),
            board: detect_board(),
        };
        Sampler { sys, nets: Networks::new_with_refreshed_list(), st, last: Instant::now(), prev_net: (0, 0), prev_disk: HashMap::new(), first: true }
    }

    pub fn sample(&mut self) -> Sample {
        std::thread::sleep(MINIMUM_CPU_UPDATE_INTERVAL);
        self.sys.refresh_cpu_all();
        self.sys.refresh_memory();
        self.sys.refresh_processes_specifics(
            ProcessesToUpdate::All, true,
            ProcessRefreshKind::nothing().with_memory().with_disk_usage(),
        );
        self.nets.refresh(true);
        let dt = self.last.elapsed().as_secs_f64().max(0.001);
        self.last = Instant::now();

        let cores: Vec<f64> = self.sys.cpus().iter().map(|c| c.cpu_usage() as f64).collect();
        let mhz = self.sys.cpus().iter().map(|c| c.frequency()).max().unwrap_or(0) as f64;

        // ổ đĩa: tổng byte đọc/ghi của mọi tiến trình
        let mut now: HashMap<u32, (u64, u64)> = HashMap::new();
        let mut agg: HashMap<String, u64> = HashMap::new();
        for (pid, p) in self.sys.processes() {
            let d = p.disk_usage();
            now.insert(pid.as_u32(), (d.total_read_bytes, d.total_written_bytes));
            *agg.entry(p.name().to_string_lossy().chars().take(40).collect()).or_default() += p.memory();
        }
        let (mut dr, mut dw) = (0u64, 0u64);
        for (pid, (r, w)) in &now {
            if let Some((pr, pw)) = self.prev_disk.get(pid) { dr += r.saturating_sub(*pr); dw += w.saturating_sub(*pw); }
        }
        self.prev_disk = now;
        let mut top: Vec<Proc> = agg.into_iter().map(|(name, mem)| Proc { name, mem }).collect();
        top.sort_by(|a, b| b.mem.cmp(&a.mem));
        top.truncate(6);

        // mạng
        let (mut sent, mut recv) = (0u64, 0u64);
        let mut ifaces = vec![];
        for (name, d) in self.nets.iter() {
            if d.total_received() + d.total_transmitted() == 0 || name == "lo" { continue; }
            sent += d.total_transmitted(); recv += d.total_received();
            ifaces.push(Iface {
                name: name.clone(), mac: d.mac_address().to_string(),
                ips: d.ip_networks().iter().map(|i| i.addr.to_string()).collect(),
                sent: d.total_transmitted(), recv: d.total_received(),
            });
        }
        let (net_up, net_down) = if self.first { (0.0, 0.0) } else {
            (sent.saturating_sub(self.prev_net.0) as f64 / dt, recv.saturating_sub(self.prev_net.1) as f64 / dt)
        };
        self.prev_net = (sent, recv);
        let (disk_r, disk_w) = if self.first { (0.0, 0.0) } else { (dr as f64 / dt, dw as f64 / dt) };
        self.first = false;

        let mut seen = std::collections::HashSet::new();
        let parts = Disks::new_with_refreshed_list().iter().filter_map(|d| {
            let mount = d.mount_point().to_string_lossy().to_string();
            let total = d.total_space();
            if total == 0 || !seen.insert(mount.clone()) { return None; }
            let used = total - d.available_space();
            Some(Part { mount, fs: d.file_system().to_string_lossy().to_string(), total, used, pct: used as f64 / total as f64 * 100.0 })
        }).collect();

        let mt = self.sys.total_memory();
        let ma = self.sys.available_memory();
        let mu = mt.saturating_sub(ma);
        Sample {
            st: self.st.clone(),
            live: Live {
                cpu: self.sys.global_cpu_usage() as f64, cores, mhz,
                mem_total: mt, mem_used: mu, mem_avail: ma,
                mem_pct: if mt > 0 { mu as f64 / mt as f64 * 100.0 } else { 0.0 },
                swap_total: self.sys.total_swap(), swap_used: self.sys.used_swap(),
                disk_r, disk_w, net_up, net_down,
                uptime: System::uptime(), procs: self.sys.processes().len(), parts, ifaces, top,
            },
        }
    }
}
