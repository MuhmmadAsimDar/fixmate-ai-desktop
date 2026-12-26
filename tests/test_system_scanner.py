from fixmate.core import system_scanner as ss
from fixmate.data.database import save_scan, get_scans

FAKE_INVENTORY = {
    "computer": {"manufacturer": "Dell Inc.", "model": "XPS 15 9520", "name": "HOME-PC", "pc_type": 2},
    "cpu": {"name": "Intel(R) Core(TM) i7-12700H", "cores": 14, "threads": 20, "max_mhz": 2300},
    "memory_modules": [{"capacity": 8 * ss.GB, "speed": 4800}, {"capacity": 8 * ss.GB, "speed": 4800}],
    "gpu": [{"name": "NVIDIA GeForce RTX 3050 Ti", "driver_version": "31.0", "h": 1920, "v": 1200, "refresh": 60}],
    "physical_disks": {"name": "Samsung PM9A1", "media": "SSD", "bus": "NVMe", "size": 512 * ss.GB, "health": "Healthy"},
    "volumes": [{"letter": "C:", "size": 500 * ss.GB, "free": 20 * ss.GB}],
    "battery": {"charge": 80, "status": 2},
    "battery_full": [50000], "battery_design": [100000],
    "os": {"caption": "Microsoft Windows 10 Pro", "build": "19045", "display_version": "22H2"},
    "device_count": 150, "problem_devices": [{"name": "Unknown device", "code": 28}],
    "net_profiles": [{"ipv4": "Internet"}],
}

def _scan(monkeypatch, inv):
    monkeypatch.setattr(ss, "_run_windows_inventory", lambda timeout=120: inv)
    return ss.scan_computer()

def test_scan_has_every_section_with_explanations(monkeypatch):
    report = _scan(monkeypatch, FAKE_INVENTORY)
    keys = [s["key"] for s in report["sections"]]
    for k in ["identity", "processor", "memory", "graphics", "storage", "motherboard",
              "battery", "display", "windows", "drivers", "network"]:
        assert k in keys
    assert all(s["explanation"] for s in report["sections"])
    by_key = {s["key"]: s for s in report["sections"]}
    assert by_key["identity"]["summary"] == "Dell Inc. XPS 15 9520"
    assert by_key["memory"]["summary"] == "16 GB RAM"
    assert by_key["storage"]["status"] == "warn"          # 4% free
    assert by_key["battery"]["status"] == "warn"          # 50% health
    assert by_key["drivers"]["status"] == "warn"          # missing driver
    assert by_key["windows"]["status"] == "warn"          # Windows 10 end of support

def test_scan_survives_empty_inventory(monkeypatch):
    report = _scan(monkeypatch, {})
    assert len(report["sections"]) == 11
    assert "MY COMPUTER" not in ss.report_to_text(report)  # title case header
    assert "PROCESSOR (CPU)" in ss.report_to_text(report)

def test_compare_and_save(monkeypatch, tmp_path):
    first = _scan(monkeypatch, FAKE_INVENTORY)
    changed = dict(FAKE_INVENTORY, memory_modules=[{"capacity": 16 * ss.GB}, {"capacity": 16 * ss.GB}])
    second = _scan(monkeypatch, changed)
    diffs = ss.compare_reports(first, second)
    assert any(label == "Installed" and new == "32 GB" for _, label, _, new in diffs)
    db = tmp_path / "t.db"
    save_scan(second, db)
    assert get_scans(db)[0]["summary"] == "Dell Inc. XPS 15 9520"
