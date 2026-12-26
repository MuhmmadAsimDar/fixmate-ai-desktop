"""Read-only system information collection for FixMate.

Nothing in this module changes settings, installs anything or contacts the
internet. On Windows, hardware details come from the built-in CIM/WMI
providers via one PowerShell call; live usage figures come from psutil.
"""
import json
import platform
import subprocess
import time
from datetime import datetime

import psutil

GB = 1024 ** 3


# ---------------------------------------------------------------------------
# Quick live metrics (used by the dashboard tiles; kept for compatibility)
# ---------------------------------------------------------------------------
def get_system_snapshot():
    """Return basic, read-only system metrics. No settings are changed."""
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\" if platform.system() == "Windows" else "/")
    try:
        battery = psutil.sensors_battery()
        battery_info = None if battery is None else {
            "percent": round(battery.percent, 1),
            "plugged": battery.power_plugged,
        }
    except (AttributeError, OSError):
        battery_info = None

    return {
        "os": f"{platform.system()} {platform.release()}",
        "processor": platform.processor() or "Not reported",
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "ram_percent": round(vm.percent, 1),
        "ram_total_gb": round(vm.total / GB, 1),
        "ram_available_gb": round(vm.available / GB, 1),
        "disk_percent": round(disk.percent, 1),
        "disk_free_gb": round(disk.free / GB, 1),
        "battery": battery_info,
    }


# ---------------------------------------------------------------------------
# Windows hardware inventory (one PowerShell call, every query read-only)
# ---------------------------------------------------------------------------
_PS_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
function D($d) { if ($d) { try { return $d.ToString('yyyy-MM-dd') } catch { return $null } } return $null }
$r = [ordered]@{}

try { $c = Get-CimInstance Win32_ComputerSystem
  $r.computer = @{ manufacturer=$c.Manufacturer; model=$c.Model; name=$c.Name; system_type=$c.SystemType;
                   total_memory=$c.TotalPhysicalMemory; pc_type=$c.PCSystemType } } catch {}
try { $p = Get-CimInstance Win32_ComputerSystemProduct; $r.product = @{ version=$p.Version } } catch {}
try { $r.enclosure = @{ types=@((Get-CimInstance Win32_SystemEnclosure).ChassisTypes) } } catch {}

try { $r.cpu = @(Get-CimInstance Win32_Processor | ForEach-Object { @{
    name=$_.Name.Trim(); manufacturer=$_.Manufacturer; cores=$_.NumberOfCores;
    threads=$_.NumberOfLogicalProcessors; max_mhz=$_.MaxClockSpeed; socket=$_.SocketDesignation;
    virtualization=$_.VirtualizationFirmwareEnabled } }) } catch {}

try { $r.memory_modules = @(Get-CimInstance Win32_PhysicalMemory | ForEach-Object { @{
    capacity=$_.Capacity; speed=$_.Speed; configured_speed=$_.ConfiguredClockSpeed;
    manufacturer=$_.Manufacturer; part=($_.PartNumber -as [string]).Trim(); slot=$_.DeviceLocator } }) } catch {}
try { $r.memory_slots = (Get-CimInstance Win32_PhysicalMemoryArray | Measure-Object MemoryDevices -Sum).Sum } catch {}

try { $r.gpu = @(Get-CimInstance Win32_VideoController | ForEach-Object { @{
    name=$_.Name; driver_version=$_.DriverVersion; driver_date=(D $_.DriverDate); adapter_ram=$_.AdapterRAM;
    h=$_.CurrentHorizontalResolution; v=$_.CurrentVerticalResolution; refresh=$_.CurrentRefreshRate;
    status=$_.Status } }) } catch {}
try { $r.monitors = @(Get-CimInstance -Namespace root\wmi WmiMonitorID | ForEach-Object {
    $n = ($_.UserFriendlyName | Where-Object { $_ -ne 0 } | ForEach-Object { [char]$_ }) -join ''
    $m = ($_.ManufacturerName | Where-Object { $_ -ne 0 } | ForEach-Object { [char]$_ }) -join ''
    @{ name=$n; maker=$m } }) } catch {}

try { $r.physical_disks = @(Get-PhysicalDisk | ForEach-Object { @{
    name=$_.FriendlyName; media=[string]$_.MediaType; bus=[string]$_.BusType; size=$_.Size;
    health=[string]$_.HealthStatus } }) } catch {}
if (-not $r.physical_disks) { try { $r.physical_disks = @(Get-CimInstance Win32_DiskDrive | ForEach-Object { @{
    name=$_.Model; media=$_.MediaType; bus=$_.InterfaceType; size=$_.Size; health=$_.Status } }) } catch {} }
try { $r.volumes = @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { @{
    letter=$_.DeviceID; label=$_.VolumeName; fs=$_.FileSystem; size=$_.Size; free=$_.FreeSpace } }) } catch {}

try { $b = Get-CimInstance Win32_BaseBoard; $r.board = @{ manufacturer=$b.Manufacturer; product=$b.Product; version=$b.Version } } catch {}
try { $bi = Get-CimInstance Win32_BIOS; $r.bios = @{ manufacturer=$bi.Manufacturer; version=$bi.SMBIOSBIOSVersion; date=(D $bi.ReleaseDate) } } catch {}
try { $r.secure_boot = Confirm-SecureBootUEFI } catch { $r.secure_boot = $null }
try { $t = Get-CimInstance -Namespace root\cimv2\security\microsofttpm Win32_Tpm; if ($t) { $r.tpm = @{ present=$true; version=$t.SpecVersion } } } catch {}

try { $r.battery = @(Get-CimInstance Win32_Battery | ForEach-Object { @{
    name=$_.Name; charge=$_.EstimatedChargeRemaining; status=$_.BatteryStatus; chemistry=$_.Chemistry } }) } catch {}
try { $r.battery_full = @(Get-CimInstance -Namespace root\wmi BatteryFullChargedCapacity | ForEach-Object { $_.FullChargedCapacity }) } catch {}
try { $r.battery_design = @(Get-CimInstance -Namespace root\wmi BatteryStaticData | ForEach-Object { $_.DesignedCapacity }) } catch {}
try { $r.battery_cycles = @(Get-CimInstance -Namespace root\wmi BatteryCycleCount | ForEach-Object { $_.CycleCount }) } catch {}

try { $o = Get-CimInstance Win32_OperatingSystem
  $cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
  $r.os = @{ caption=$o.Caption; version=$o.Version; build=$o.BuildNumber; ubr=$cv.UBR; display_version=$cv.DisplayVersion;
             release_id=$cv.ReleaseId; arch=$o.OSArchitecture; install_date=(D $o.InstallDate);
             last_boot=(D $o.LastBootUpTime); registered_user=$o.RegisteredUser } } catch {}
try { $a = Get-CimInstance SoftwareLicensingProduct -Filter "ApplicationID='55c92734-d682-4d71-983e-d6ec3f16059f' AND PartialProductKey IS NOT NULL" | Select-Object -First 1
  $r.activation = $a.LicenseStatus } catch {}
try { $h = Get-CimInstance Win32_QuickFixEngineering | Where-Object { $_.InstalledOn } | Sort-Object InstalledOn -Descending | Select-Object -First 1
  $r.last_update = @{ id=$h.HotFixID; date=(D $h.InstalledOn) } } catch {}

try { $all = @(Get-CimInstance Win32_PnPEntity); $r.device_count = $all.Count
  $r.problem_devices = @($all | Where-Object { $_.ConfigManagerErrorCode -ne 0 } | ForEach-Object { @{
    name=$_.Name; code=$_.ConfigManagerErrorCode; class=$_.PNPClass } }) } catch {}

try { $r.net_adapters = @(Get-CimInstance Win32_NetworkAdapter -Filter 'PhysicalAdapter=True' | ForEach-Object { @{
    name=$_.NetConnectionID; description=$_.Name; status=$_.NetConnectionStatus; speed=$_.Speed; mac=$_.MACAddress } }) } catch {}
try { $r.net_profiles = @(Get-NetConnectionProfile | ForEach-Object { @{
    alias=$_.InterfaceAlias; name=$_.Name; ipv4=[string]$_.IPv4Connectivity } }) } catch {}
try { $w = (netsh wlan show interfaces) -join "`n"
  $ssid = [regex]::Match($w, '(?m)^\s*SSID\s*:\s*(.+)$').Groups[1].Value.Trim()
  $sig  = [regex]::Match($w, '(?m)^\s*Signal\s*:\s*(\d+)%').Groups[1].Value
  $rt   = [regex]::Match($w, '(?m)^\s*Radio type\s*:\s*(.+)$').Groups[1].Value.Trim()
  if ($ssid) { $r.wifi = @{ ssid=$ssid; signal=$sig; radio=$rt } } } catch {}

$r | ConvertTo-Json -Depth 5 -Compress
"""


def _run_windows_inventory(timeout=120):
    """Run the read-only PowerShell inventory and return a dict (empty on failure)."""
    if platform.system() != "Windows":
        return {}
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-Command", _PS_SCRIPT],
            stdin=subprocess.DEVNULL,  # required in a windowed .exe, which has no console input
            capture_output=True, text=True, timeout=timeout, creationflags=flags,
            encoding="utf-8", errors="replace",
        )
        out = proc.stdout.strip()
        return json.loads(out) if out else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _gb(num_bytes, digits=1):
    try:
        return round(float(num_bytes) / GB, digits)
    except (TypeError, ValueError):
        return None


def _fmt_gb(num_bytes):
    value = _gb(num_bytes)
    if value is None:
        return "Not reported"
    return f"{value / 1024:.2f} TB" if value >= 1000 else f"{value:g} GB"


def _clean(value, default="Not reported"):
    if value is None:
        return default
    text = str(value).replace("\x00", "").strip()
    junk = {"", "to be filled by o.e.m.", "default string", "system product name",
            "system manufacturer", "not applicable", "none", "o.e.m."}
    return default if text.lower() in junk else text


def _section(key, title, summary, explanation, items, status="ok"):
    """status is one of ok / info / warn and only affects how the UI tints the card."""
    return {
        "key": key, "title": title, "summary": summary, "explanation": explanation,
        "items": [[label, str(value)] for label, value in items if value not in (None, "")],
        "status": status,
    }


_CHASSIS_LAPTOP = {8, 9, 10, 11, 12, 14, 18, 21, 30, 31, 32}
_BATTERY_STATUS = {1: "On battery", 2: "Plugged in", 3: "Fully charged", 4: "Low", 5: "Critical",
                   6: "Charging", 7: "Charging (high)", 8: "Charging (low)", 9: "Charging (critical)",
                   11: "Partially charged"}
_NET_STATUS = {0: "Disconnected", 1: "Connecting", 2: "Connected", 3: "Disconnecting",
               4: "Hardware not present", 5: "Hardware disabled", 7: "Cable unplugged"}
_LICENSE = {0: "Not activated", 1: "Activated", 2: "Grace period", 3: "Grace period",
            4: "Grace period", 5: "Notification mode", 6: "Extended grace period"}


# ---------------------------------------------------------------------------
# Section builders — each turns raw data into numbers + a plain explanation
# ---------------------------------------------------------------------------
def _identity(inv):
    c = inv.get("computer") or {}
    maker = _clean(c.get("manufacturer"))
    model = _clean(c.get("model"))
    version = _clean((inv.get("product") or {}).get("version"), "")
    chassis = set(_as_list((inv.get("enclosure") or {}).get("types")))
    is_laptop = bool(chassis & _CHASSIS_LAPTOP) or c.get("pc_type") == 2
    kind = "Laptop" if is_laptop else "Desktop / all-in-one"
    name = c.get("name") or platform.node()
    if model != "Not reported" and maker != "Not reported" and not model.lower().startswith(maker.lower()):
        summary = f"{maker} {model}"
    else:
        summary = model if model != "Not reported" else name
    return _section(
        "identity", "Computer identity", summary,
        f"This is a {kind.split(' ')[0].lower()} computer named \"{name}\". The brand and model are what a "
        "technician or the manufacturer's support site will ask for first.",
        [("Brand", maker), ("Model", model), ("Model version", version), ("Type", kind),
         ("Device name", name), ("System type", c.get("system_type"))],
        status="info",
    )


def _processor(inv):
    cpus = _as_list(inv.get("cpu"))
    cpu = cpus[0] if cpus else {}
    name = _clean(cpu.get("name"), platform.processor() or "Not reported")
    cores = cpu.get("cores") or psutil.cpu_count(logical=False)
    threads = cpu.get("threads") or psutil.cpu_count(logical=True)
    mhz = cpu.get("max_mhz")
    try:
        freq = psutil.cpu_freq()
        current = round(freq.current / 1000, 2) if freq and freq.current else None
    except (OSError, NotImplementedError):
        current = None
    usage = psutil.cpu_percent(interval=0.5)
    speed = f"{mhz / 1000:.2f} GHz" if mhz else "Not reported"

    if cores and cores >= 8:
        rating = "That is plenty for everyday work, gaming and most creative apps."
    elif cores and cores >= 4:
        rating = "That is comfortable for browsing, office work and video calls."
    else:
        rating = "That is fine for light tasks, but heavy apps may feel slow."
    busy = " It is very busy right now, which can make the computer feel slow." if usage >= 80 else ""
    return _section(
        "processor", "Processor (CPU)", name,
        f"The processor is the computer's \"brain\" that runs every program. Yours has {cores} cores "
        f"(separate workers) and can handle {threads} tasks at once. {rating}{busy}",
        [("Model", name), ("Cores", cores), ("Threads", threads), ("Base speed", speed),
         ("Current speed", f"{current} GHz" if current else None), ("Current usage", f"{usage:.0f}%"),
         ("Socket", cpu.get("socket")),
         ("Virtualization", {True: "Enabled", False: "Disabled"}.get(cpu.get("virtualization")))],
        status="warn" if usage >= 80 else "ok",
    )


def _memory(inv):
    vm = psutil.virtual_memory()
    total = _gb(vm.total)
    used = _gb(vm.total - vm.available)
    avail = _gb(vm.available)
    modules = _as_list(inv.get("memory_modules"))
    installed = sum(float(m.get("capacity") or 0) for m in modules)
    installed_gb = round(installed / GB) if installed else round(total)
    speeds = [m.get("configured_speed") or m.get("speed") for m in modules if (m.get("configured_speed") or m.get("speed"))]
    slots = inv.get("memory_slots")

    if installed_gb < 8:
        rating = "That is on the low side today; many browser tabs or apps at once may slow things down."
    elif installed_gb < 16:
        rating = "That is enough for everyday use."
    else:
        rating = "That is plenty for most people, including multitasking and gaming."
    high = vm.percent >= 85
    return _section(
        "memory", "Memory (RAM)", f"{installed_gb} GB RAM",
        f"Your computer has {installed_gb} GB of RAM. This is the short-term memory Windows uses to keep "
        f"open apps running. Right now {used} GB ({vm.percent:.0f}%) is in use and {avail} GB is free. "
        f"{rating}" + (" Memory is nearly full right now — closing unused apps should help." if high else ""),
        [("Installed", f"{installed_gb} GB"), ("Usable by Windows", f"{total} GB"),
         ("Currently used", f"{used} GB ({vm.percent:.0f}%)"), ("Available", f"{avail} GB"),
         ("Speed", f"{max(speeds)} MT/s" if speeds else None),
         ("Memory sticks", f"{len(modules)}" + (f" of {slots} slots used" if slots else "") if modules else None),
         ("Maker", ", ".join(sorted({_clean(m.get('manufacturer')) for m in modules})) if modules else None)],
        status="warn" if high else "ok",
    )


def _graphics(inv):
    gpus = _as_list(inv.get("gpu"))
    names = [_clean(g.get("name")) for g in gpus] or ["Not reported"]
    items = []
    for i, g in enumerate(gpus, 1):
        prefix = f"GPU {i}" if len(gpus) > 1 else "GPU"
        items.append((prefix, _clean(g.get("name"))))
        items.append((f"{prefix} driver", f"{_clean(g.get('driver_version'))}"
                      + (f" ({g['driver_date']})" if g.get("driver_date") else "")))
    dedicated = any(k in " ".join(names).lower() for k in ("nvidia", "geforce", "radeon rx", "arc a", "quadro", "rtx"))
    expl = ("Your computer has a dedicated graphics card, which is good for gaming, video editing and 3D work."
            if dedicated else
            "Your computer uses graphics built into the processor. That is fine for videos, browsing and office "
            "work, but demanding games may struggle.")
    if len(gpus) > 1:
        expl += " It has more than one graphics chip; Windows switches between them to save battery."
    return _section("graphics", "Graphics", " + ".join(names),
                    "The graphics chip draws everything you see on screen. " + expl, items)


def _display(inv):
    gpus = [g for g in _as_list(inv.get("gpu")) if g.get("h")]
    monitors = _as_list(inv.get("monitors"))
    items = []
    summary = "Not reported"
    if gpus:
        g = gpus[0]
        summary = f"{g['h']} × {g['v']}" + (f" at {g['refresh']} Hz" if g.get("refresh") else "")
        items += [("Resolution", f"{g['h']} × {g['v']}"), ("Refresh rate", f"{g.get('refresh')} Hz" if g.get("refresh") else None)]
    for i, m in enumerate(monitors, 1):
        label = f"Screen {i}" if len(monitors) > 1 else "Screen"
        parts = [_clean(m.get(k), "") for k in ("maker", "name")]
        items.append((label, " ".join(x for x in parts if x) or "Generic display"))
    hz = gpus[0].get("refresh") if gpus else None
    smooth = (" A refresh rate above 60 Hz makes motion look smoother." if hz and hz > 60 else "")
    return _section(
        "display", "Display", summary,
        "Resolution is how many dots (pixels) make up the picture — more means sharper text and images. "
        "Refresh rate is how many times per second the picture updates." + smooth, items, status="info")


def _storage(inv):
    disks = _as_list(inv.get("physical_disks"))
    vols = _as_list(inv.get("volumes"))
    if not vols:  # non-Windows / fallback
        for p in psutil.disk_partitions():
            try:
                u = psutil.disk_usage(p.mountpoint)
                vols.append({"letter": p.mountpoint, "size": u.total, "free": u.free, "fs": p.fstype})
            except (PermissionError, OSError):
                pass
    items, warn, notes = [], False, []
    has_ssd = has_hdd = False
    for d in disks:
        media = str(d.get("media") or "")
        bus = str(d.get("bus") or "")
        kind = "SSD" if media.upper() == "SSD" or bus.upper() == "NVME" else ("Hard drive (HDD)" if media.upper() == "HDD" else media or "Drive")
        has_ssd |= kind == "SSD"
        has_hdd |= kind.startswith("Hard")
        health = _clean(d.get("health"), "Unknown")
        if health.lower() not in ("healthy", "ok", "unknown"):
            warn = True
            notes.append(f"Windows reports the drive \"{_clean(d.get('name'))}\" as \"{health}\" — back up your files soon.")
        items.append((_clean(d.get("name")), f"{kind}, {_fmt_gb(d.get('size'))}, {bus} — health: {health}"))
    total_free = 0
    for v in vols:
        size, free = float(v.get("size") or 0), float(v.get("free") or 0)
        if size and size < GB:  # hidden system partitions (e.g. "System Reserved")
            continue
        total_free += free
        pct_free = (free / size * 100) if size else 0
        label = f"{str(v.get('letter')).rstrip(':')}: drive" + (f" ({v['label']})" if v.get("label") else "")
        items.append((label, f"{_fmt_gb(free)} free of {_fmt_gb(size)} ({pct_free:.0f}% free)"))
        if size and pct_free < 15:
            warn = True
            notes.append(f"{label} is almost full. Windows needs free space to update and run smoothly.")
    main = disks[0] if disks else {}
    summary = (f"{_fmt_gb(main.get('size'))} {'SSD' if has_ssd else 'drive'}" if disks else
               f"{_fmt_gb(total_free)} free")
    expl = "Storage is where your files, apps and Windows itself are kept, even when the computer is off. "
    if has_ssd:
        expl += "You have an SSD, which is fast and makes starting Windows and opening apps quick. "
    elif has_hdd:
        expl += ("Your main drive is a traditional hard drive. These are slower than SSDs; upgrading to an "
                 "SSD is one of the most noticeable speed improvements for an older computer. ")
    expl += " ".join(notes)
    return _section("storage", "Storage", summary, expl.strip(), items, status="warn" if warn else "ok")


def _motherboard(inv):
    b = inv.get("board") or {}
    bios = inv.get("bios") or {}
    tpm = inv.get("tpm") or {}
    sb = inv.get("secure_boot")
    summary = " ".join(x for x in (_clean(b.get("manufacturer"), ""), _clean(b.get("product"), "")) if x) or "Not reported"
    return _section(
        "motherboard", "Motherboard & firmware", summary,
        "The motherboard is the main circuit board that connects every part together. The BIOS/UEFI is its "
        "built-in startup software. Secure Boot and TPM are security features Windows 11 requires.",
        [("Manufacturer", _clean(b.get("manufacturer"))), ("Model", _clean(b.get("product"))),
         ("BIOS version", _clean(bios.get("version"))), ("BIOS date", bios.get("date")),
         ("BIOS maker", _clean(bios.get("manufacturer"))),
         ("Secure Boot", {True: "On", False: "Off"}.get(sb, "Unknown / legacy BIOS")),
         ("TPM security chip", ("Present (version " + str(tpm.get("version", "")).split(",")[0].strip() + ")")
          if tpm.get("present") else "Not detected (may need admin rights to see)")],
        status="info",
    )


def _battery(inv):
    bats = _as_list(inv.get("battery"))
    try:
        live = psutil.sensors_battery()
    except (AttributeError, OSError):
        live = None
    if not bats and live is None:
        return _section("battery", "Battery", "No battery",
                        "No battery was found. This is normal for a desktop computer.", [], status="info")
    b = bats[0] if bats else {}
    charge = live.percent if live else b.get("charge")
    plugged = live.power_plugged if live else None
    status = _BATTERY_STATUS.get(b.get("status"), "Plugged in" if plugged else ("On battery" if plugged is False else "Unknown"))
    full = sum(int(x) for x in _as_list(inv.get("battery_full")) if x)
    design = sum(int(x) for x in _as_list(inv.get("battery_design")) if x)
    cycles = next((c for c in _as_list(inv.get("battery_cycles")) if c), None)
    health = round(full / design * 100) if full and design else None
    items = [("Charge", f"{charge:.0f}%" if charge is not None else None), ("Status", status)]
    if live and live.secsleft not in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN) and live.secsleft > 0:
        h, m = divmod(live.secsleft // 60, 60)
        items.append(("Time remaining (estimate)", f"{h} h {m} min"))
    if health:
        items.append(("Health estimate", f"{min(health, 100)}% of original capacity"))
    if cycles:
        items.append(("Charge cycles", cycles))
    items.append(("Name", _clean(b.get("name"), None)))

    expl = f"Your battery is at {charge:.0f}% and is {status.lower()}. " if charge is not None else ""
    warn = False
    if health:
        if health >= 80:
            expl += f"It still holds about {min(health, 100)}% of its original capacity, which is healthy."
        elif health >= 60:
            expl += f"It now holds about {health}% of its original capacity, so it won't last as long as when new. This is normal wear."
        else:
            warn = True
            expl += (f"It now holds only about {health}% of its original capacity. A battery replacement would "
                     "noticeably improve how long the laptop runs unplugged.")
    else:
        expl += "Windows did not report the battery's wear level (this sometimes needs administrator rights)."
    return _section("battery", "Battery", f"{charge:.0f}% — {status}" if charge is not None else status,
                    expl, items, status="warn" if warn else "ok")


def _windows(inv):
    o = inv.get("os") or {}
    caption = _clean(o.get("caption"), f"{platform.system()} {platform.release()}").replace("Microsoft ", "")
    build = o.get("build") or platform.version()
    full_build = f"{build}.{o['ubr']}" if o.get("ubr") else str(build)
    version = o.get("display_version") or o.get("release_id")
    act = inv.get("activation")
    upd = inv.get("last_update") or {}
    boot = psutil.boot_time()
    up_h = (time.time() - boot) / 3600
    uptime = f"{int(up_h // 24)} days {int(up_h % 24)} h" if up_h >= 24 else f"{up_h:.1f} hours"

    warn = False
    expl = f"You are running {caption}" + (f" version {version}" if version else "") + ". "
    if "Windows 10" in caption:
        warn = True
        expl += ("Microsoft ended free security updates for Windows 10 in October 2025, so upgrading to "
                 "Windows 11 (if your computer supports it) or enrolling in Extended Security Updates is recommended. ")
    elif "Windows 11" in caption:
        expl += "This is Microsoft's current version of Windows. "
    if act is not None and act != 1:
        warn = True
        expl += "Windows does not appear to be activated. "
    if up_h > 24 * 7:
        expl += f"The computer hasn't fully restarted in {uptime}; a restart often clears slowdowns and finishes updates."
    return _section(
        "windows", "Windows", caption + (f" ({version})" if version else ""), expl.strip(),
        [("Edition", caption), ("Version", version), ("Build", full_build), ("Architecture", o.get("arch")),
         ("Activation", _LICENSE.get(act, "Unknown") if act is not None else None),
         ("Installed on", o.get("install_date")),
         ("Latest update installed", f"{upd.get('id')} on {upd.get('date')}" if upd.get("id") else None),
         ("Running since last restart", uptime)],
        status="warn" if warn else "ok",
    )


def _drivers(inv):
    count = inv.get("device_count")
    problems = _as_list(inv.get("problem_devices"))
    items = [("Devices found", count)]
    for p in problems[:12]:
        reason = {22: "disabled", 28: "driver not installed", 10: "cannot start", 43: "reported a problem",
                  45: "not currently connected"}.get(p.get("code"), f"error code {p.get('code')}")
        items.append((_clean(p.get("name"), "Unknown device"), reason))
    gpus = _as_list(inv.get("gpu"))
    for g in gpus:
        items.append((f"Graphics driver ({_clean(g.get('name'))})", _clean(g.get("driver_version"))))
    real = [p for p in problems if p.get("code") not in (22, 45)]
    if count is None:
        summary, expl = "Not reported", "Device information could not be read on this computer."
    elif not real:
        summary = f"{count} devices — no problems"
        expl = ("Drivers are small programs that let Windows talk to each piece of hardware. Windows reports no "
                "devices with driver problems.")
    else:
        summary = f"{len(real)} device(s) need attention"
        expl = ("Drivers are small programs that let Windows talk to each piece of hardware. Some devices are "
                "reporting a problem — the item may not work until its driver is installed or updated, usually "
                "from the computer maker's support website or Windows Update.")
    return _section("drivers", "Devices & drivers", summary, expl, items, status="warn" if real else "ok")


def _network(inv):
    adapters = _as_list(inv.get("net_adapters"))
    profiles = _as_list(inv.get("net_profiles"))
    wifi = inv.get("wifi") or {}
    internet = any(p.get("ipv4") == "Internet" for p in profiles)
    items = []
    connected = []
    for a in adapters:
        st = _NET_STATUS.get(a.get("status"), "Unknown")
        if st == "Connected":
            connected.append(a.get("name") or a.get("description"))
        spd = a.get("speed")
        try:
            spd_txt = f", {int(spd) / 1e6:g} Mbps" if spd and int(spd) < 1e12 and st == "Connected" else ""
        except (TypeError, ValueError):
            spd_txt = ""
        items.append((a.get("name") or "Adapter", f"{st}{spd_txt} — {_clean(a.get('description'))}"))
    if wifi:
        items.insert(0, ("Wi-Fi network", wifi.get("ssid")))
        if wifi.get("signal"):
            items.insert(1, ("Wi-Fi signal", f"{wifi['signal']}%"))
        if wifi.get("radio"):
            items.insert(2, ("Wi-Fi standard", wifi.get("radio")))
    if not adapters:  # non-Windows fallback
        for name, st in psutil.net_if_stats().items():
            items.append((name, "Up" if st.isup else "Down"))
    items.insert(0, ("Internet", "Connected" if internet else ("No internet access" if profiles else "Unknown")))

    if internet:
        via = f" through Wi-Fi network \"{wifi['ssid']}\"" if wifi.get("ssid") else ""
        expl = f"Your computer is connected to the internet{via}."
        if wifi.get("signal") and int(wifi["signal"]) < 50:
            expl += " The Wi-Fi signal is weak, which can cause slow or dropping connections — try moving closer to the router."
        summary = "Online" + (f" — {wifi['ssid']}" if wifi.get("ssid") else "")
    elif connected:
        expl = "A network is connected, but Windows reports no internet access. The router or internet provider may be the cause."
        summary = "Connected, no internet"
    else:
        expl = "No network connection is active right now."
        summary = "Offline"
    return _section("network", "Network", summary,
                    "Network adapters are how your computer connects by Wi-Fi or cable. " + expl,
                    items, status="ok" if internet else "warn")


def scan_computer():
    """Collect everything FixMate can read about this computer into one report.

    Read-only. Takes a few seconds on Windows. Every section degrades to
    "Not reported" rather than failing, so a partial scan still returns.
    """
    started = time.time()
    inv = _run_windows_inventory()
    builders = [_identity, _processor, _memory, _graphics, _storage, _motherboard,
                _battery, _display, _windows, _drivers, _network]
    sections = []
    for build in builders:
        try:
            sections.append(build(inv))
        except Exception as exc:  # one broken section must not break the scan
            name = build.__name__.strip("_").replace("_", " ").title()
            sections.append(_section(build.__name__.strip("_"), name, "Not available",
                                     f"This information could not be read ({exc}).", [], status="info"))
    return {
        "scanned_at": datetime.now().isoformat(timespec="seconds"),
        "duration_seconds": round(time.time() - started, 1),
        "inventory_available": bool(inv),
        "sections": sections,
    }


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------
def report_to_text(report, explanations=True):
    """Plain-text version of a scan, for copying or sending to a technician."""
    when = report.get("scanned_at", "").replace("T", " ")
    lines = ["FixMate AI — My Computer Report", f"Scanned: {when}", "=" * 46]
    for s in report["sections"]:
        lines += ["", f"{s['title'].upper()}: {s['summary']}"]
        lines += [f"  {label}: {value}" for label, value in s["items"]]
        if explanations:
            lines.append(f"  → {s['explanation']}")
    lines += ["", "Generated by FixMate AI (read-only scan, no settings were changed)."]
    return "\n".join(lines)


def report_to_html(report):
    """Printable HTML version of a scan (used for the PDF export)."""
    from html import escape
    when = escape(report.get("scanned_at", "").replace("T", " "))
    parts = [
        "<html><body style='font-family:Segoe UI,Arial;color:#111;'>",
        "<h1 style='color:#1d4ed8;margin-bottom:0'>My Computer Report</h1>",
        f"<p style='color:#555'>FixMate AI &middot; scanned {when}</p>",
    ]
    for s in report["sections"]:
        color = {"warn": "#b45309", "ok": "#15803d"}.get(s["status"], "#1d4ed8")
        parts.append(f"<h2 style='color:{color};margin-bottom:2px'>{escape(s['title'])}</h2>")
        parts.append(f"<p style='font-size:15px;margin-top:0'><b>{escape(s['summary'])}</b></p>")
        if s["items"]:
            parts.append("<table cellpadding='3' style='border-collapse:collapse'>")
            for label, value in s["items"]:
                parts.append(f"<tr><td style='color:#555;padding-right:16px'>{escape(label)}</td>"
                             f"<td>{escape(value)}</td></tr>")
            parts.append("</table>")
        parts.append(f"<p style='color:#333'><i>{escape(s['explanation'])}</i></p>")
    parts.append("<p style='color:#777;font-size:11px'>Read-only scan. No settings were changed.</p></body></html>")
    return "".join(parts)


def compare_reports(old, new):
    """Return a list of (section, label, old_value, new_value) that changed between two scans.

    Values that change on every scan (usage, free memory, uptime) are ignored.
    """
    volatile = {"Current usage", "Current speed", "Currently used", "Available", "Charge", "Status",
                "Time remaining (estimate)", "Running since last restart", "Wi-Fi signal"}
    def flat(rep):
        return {(s["title"], label): value for s in rep["sections"] for label, value in s["items"]
                if label not in volatile and "free of" not in value and s["key"] != "network"}
    a, b = flat(old), flat(new)
    changes = []
    for key in sorted(set(a) | set(b)):
        if a.get(key) != b.get(key):
            changes.append((key[0], key[1], a.get(key, "—"), b.get(key, "—")))
    return changes
