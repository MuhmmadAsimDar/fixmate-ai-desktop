# Synthetic educational priors and likelihoods.
# Each likelihood pair is (P(answer=Yes | cause), P(answer=No | cause)).
# These values are not measured real-world diagnostic statistics.

PROBLEMS = {
    "slow": {
        "title": "Computer running slowly",
        "questions": {
            "high_cpu": "Is CPU usage frequently very high when the computer feels slow?",
            "high_ram": "Is memory (RAM) usage frequently above 85%?",
            "low_disk": "Is the system drive almost full (less than about 10% free)?",
            "many_startup": "Do many applications open automatically when Windows starts?",
        },
        "causes": {
            "Heavy background applications": {
                "prior": 0.40,
                "likelihoods": {"high_cpu": (0.85, 0.15), "high_ram": (0.65, 0.35), "low_disk": (0.25, 0.75), "many_startup": (0.70, 0.30)}
            },
            "Insufficient available memory": {
                "prior": 0.30,
                "likelihoods": {"high_cpu": (0.45, 0.55), "high_ram": (0.85, 0.15), "low_disk": (0.20, 0.80), "many_startup": (0.45, 0.55)}
            },
            "Low storage space": {
                "prior": 0.30,
                "likelihoods": {"high_cpu": (0.25, 0.75), "high_ram": (0.25, 0.75), "low_disk": (0.90, 0.10), "many_startup": (0.20, 0.80)}
            },
        },
        "rules": [
            {"when": {"low_disk": True}, "message": "The system drive has very little free space; investigate storage usage."},
            {"when": {"high_ram": True, "many_startup": True}, "message": "High memory use and many startup apps may be contributing to slow performance."},
        ],
        "actions": {
            "Heavy background applications": "Open Task Manager and review which applications are using CPU. Close only applications you recognize and do not need.",
            "Insufficient available memory": "Review memory use in Task Manager and close unnecessary applications. If this happens regularly, ask a technician whether a RAM upgrade is supported.",
            "Low storage space": "Review Storage settings and uninstall or move files you recognize and no longer need. Back up important files before deleting anything.",
        },
    },
    "overheating": {
        "title": "Laptop overheating",
        "questions": {
            "hot_case": "Does the laptop chassis feel unusually hot?",
            "fan_noise": "Is the cooling fan unusually loud or constantly running?",
            "high_cpu": "Is CPU usage high while the laptop becomes hot?",
            "blocked_vents": "Are air vents visibly blocked or is the laptop used on a soft surface?",
        },
        "causes": {
            "Restricted airflow": {
                "prior": 0.40,
                "likelihoods": {"hot_case": (0.75, 0.25), "fan_noise": (0.65, 0.35), "high_cpu": (0.35, 0.65), "blocked_vents": (0.90, 0.10)}
            },
            "High processor workload": {
                "prior": 0.35,
                "likelihoods": {"hot_case": (0.70, 0.30), "fan_noise": (0.70, 0.30), "high_cpu": (0.90, 0.10), "blocked_vents": (0.20, 0.80)}
            },
            "Cooling system issue": {
                "prior": 0.25,
                "likelihoods": {"hot_case": (0.85, 0.15), "fan_noise": (0.80, 0.20), "high_cpu": (0.30, 0.70), "blocked_vents": (0.30, 0.70)}
            },
        },
        "rules": [
            {"when": {"blocked_vents": True}, "message": "Blocked vents or soft surfaces may restrict airflow."},
            {"when": {"hot_case": True, "fan_noise": True, "high_cpu": False}, "message": "Heat and fan noise without high CPU load may warrant a cooling-system inspection."},
        ],
        "actions": {
            "Restricted airflow": "Shut down if temperatures seem extreme. Place the laptop on a hard, flat surface and keep vents unobstructed.",
            "High processor workload": "Review CPU usage in Task Manager and close only unnecessary applications you recognize.",
            "Cooling system issue": "If overheating persists, stop intensive use and arrange a qualified technician inspection. Do not open the power supply or attempt internal repairs unless qualified.",
        },
    },
    "battery": {
        "title": "Battery or charging issue",
        "questions": {
            "not_charging": "Does Windows show that the battery is not charging?",
            "rapid_drain": "Does the battery percentage drop unusually quickly?",
            "adapter_issue": "Does charging change when you gently reposition the external charger connection?",
            "swollen": "Does the battery or laptop case appear swollen or bulged?",
        },
        "causes": {
            "Charger or connection issue": {
                "prior": 0.40,
                "likelihoods": {"not_charging": (0.80, 0.20), "rapid_drain": (0.20, 0.80), "adapter_issue": (0.85, 0.15), "swollen": (0.02, 0.98)}
            },
            "Battery wear": {
                "prior": 0.40,
                "likelihoods": {"not_charging": (0.55, 0.45), "rapid_drain": (0.90, 0.10), "adapter_issue": (0.15, 0.85), "swollen": (0.10, 0.90)}
            },
            "Charging hardware fault": {
                "prior": 0.20,
                "likelihoods": {"not_charging": (0.85, 0.15), "rapid_drain": (0.35, 0.65), "adapter_issue": (0.45, 0.55), "swollen": (0.05, 0.95)}
            },
        },
        "rules": [
            {"when": {"swollen": True}, "message": "SAFETY ALERT: possible battery swelling. Stop using and charging the device and seek professional service."},
            {"when": {"adapter_issue": True}, "message": "A charger, cable or external connection issue may be present."},
        ],
        "actions": {
            "Charger or connection issue": "Stop using damaged chargers or cables. If the charger or port is damaged, have it inspected by a technician.",
            "Battery wear": "Check the manufacturer's battery health guidance. Consider professional battery testing if runtime is consistently poor.",
            "Charging hardware fault": "Have the charging port and internal charging circuitry inspected by a qualified technician.",
        },
    },
    "internet": {
        "title": "Internet connectivity issue",
        "questions": {
            "other_devices": "Do other devices connect to the same Wi-Fi network successfully?",
            "wifi_connected": "Does Windows show that your computer is connected to Wi-Fi?",
            "no_websites": "Are websites failing to load even though Wi-Fi says connected?",
            "recent_change": "Did the issue begin after a network or Windows setting change?",
        },
        "causes": {
            "Router or internet service issue": {
                "prior": 0.35,
                "likelihoods": {"other_devices": (0.85, 0.15), "wifi_connected": (0.50, 0.50), "no_websites": (0.70, 0.30), "recent_change": (0.20, 0.80)}
            },
            "Computer Wi-Fi connection issue": {
                "prior": 0.40,
                "likelihoods": {"other_devices": (0.15, 0.85), "wifi_connected": (0.35, 0.65), "no_websites": (0.60, 0.40), "recent_change": (0.35, 0.65)}
            },
            "DNS or configuration issue": {
                "prior": 0.25,
                "likelihoods": {"other_devices": (0.15, 0.85), "wifi_connected": (0.90, 0.10), "no_websites": (0.90, 0.10), "recent_change": (0.55, 0.45)}
            },
        },
        "rules": [
            {"when": {"other_devices": False}, "message": "If other devices also fail, investigate the router or internet service."},
            {"when": {"wifi_connected": True, "no_websites": True}, "message": "The device may be connected to Wi-Fi but unable to reach websites; DNS or upstream connectivity may be involved."},
        ],
        "actions": {
            "Router or internet service issue": "Check router status and whether your internet provider reports an outage. Avoid factory-resetting the router without its setup details.",
            "Computer Wi-Fi connection issue": "Turn Wi-Fi off and on, then reconnect to the correct network. Do not share your Wi-Fi password with FixMate.",
            "DNS or configuration issue": "Use Windows Network Troubleshooter and check DNS settings. Record existing settings before changing them.",
        },
    },
    "startup": {
        "title": "Windows startup problem",
        "questions": {
            "slow_boot": "Does Windows take unusually long to reach the desktop?",
            "error_message": "Do you see an error message during startup?",
            "recent_update": "Did the issue start after a Windows update or software installation?",
            "restarts": "Does the computer restart repeatedly before Windows loads?",
        },
        "causes": {
            "Startup application overload": {
                "prior": 0.40,
                "likelihoods": {"slow_boot": (0.85, 0.15), "error_message": (0.15, 0.85), "recent_update": (0.20, 0.80), "restarts": (0.05, 0.95)}
            },
            "Update or driver issue": {
                "prior": 0.35,
                "likelihoods": {"slow_boot": (0.45, 0.55), "error_message": (0.65, 0.35), "recent_update": (0.85, 0.15), "restarts": (0.45, 0.55)}
            },
            "Windows boot or hardware issue": {
                "prior": 0.25,
                "likelihoods": {"slow_boot": (0.50, 0.50), "error_message": (0.75, 0.25), "recent_update": (0.30, 0.70), "restarts": (0.90, 0.10)}
            },
        },
        "rules": [
            {"when": {"restarts": True}, "message": "Repeated restarts before Windows loads require careful investigation; avoid repeated forced shutdowns."},
            {"when": {"recent_update": True, "error_message": True}, "message": "The timing suggests a possible update or driver-related issue."},
        ],
        "actions": {
            "Startup application overload": "Review Startup apps in Task Manager. Disable only items you recognize and can safely run manually.",
            "Update or driver issue": "Record the exact error and review Windows Update history. Use official manufacturer or Microsoft guidance.",
            "Windows boot or hardware issue": "Back up data if possible and seek qualified support, especially if the device repeatedly restarts or cannot boot.",
        },
    },
    "no_power": {
        "title": "Computer won't turn on",
        "questions": {
            "lights_on": "When you press the power button, does any light come on (power light, keyboard light, charging light)?",
            "fans_spin": "Do you hear a fan, a click or any sound at all when you press the power button?",
            "other_outlet": "Is it still dead when plugged into a different wall socket that you know works?",
            "recent_event": "Did it stop working right after a power cut, storm, drop or liquid spill?",
            "burning_smell": "Do you notice a burning smell, smoke, sparks or a swollen battery?",
        },
        "causes": {
            "Wall socket, cable or charger": {
                "prior": 0.40,
                "likelihoods": {"lights_on": (0.05, 0.95), "fans_spin": (0.03, 0.97), "other_outlet": (0.35, 0.65), "recent_event": (0.25, 0.75), "burning_smell": (0.05, 0.95)}
            },
            "Power supply or battery failure": {
                "prior": 0.35,
                "likelihoods": {"lights_on": (0.15, 0.85), "fans_spin": (0.10, 0.90), "other_outlet": (0.90, 0.10), "recent_event": (0.60, 0.40), "burning_smell": (0.25, 0.75)}
            },
            "Motherboard or power button fault": {
                "prior": 0.25,
                "likelihoods": {"lights_on": (0.45, 0.55), "fans_spin": (0.35, 0.65), "other_outlet": (0.90, 0.10), "recent_event": (0.55, 0.45), "burning_smell": (0.15, 0.85)}
            },
        },
        "rules": [
            {"when": {"burning_smell": True}, "message": "SAFETY ALERT: smoke, burning smells, sparks or swelling point to an electrical fault."},
            {"when": {"lights_on": False, "fans_spin": False}, "message": "No sign of power at all usually means the problem is before the motherboard: socket, cable, charger or power supply."},
            {"when": {"recent_event": True}, "message": "Damage after a power cut, drop or spill is common. If liquid got inside, do not keep trying to switch it on."},
        ],
        "safety_action": "Unplug the computer from the wall now and do not switch it on again. Have a qualified technician inspect it before further use.",
        "actions": {
            "Wall socket, cable or charger": "Test the wall socket with a lamp or phone charger, skip extension boards, and push the cable in firmly at both ends. For a laptop, borrow a compatible charger if you can. Then unplug everything, hold the power button for 30 seconds, plug back in and try again.",
            "Power supply or battery failure": "The power supply (desktop) or charger/battery (laptop) has probably failed. These parts are usually replaceable. Never open a desktop power supply: it can hold a dangerous charge even when unplugged. A technician or the manufacturer can confirm and replace it.",
            "Motherboard or power button fault": "Unplug every USB device and try again. If it still won't start, take it to a qualified technician and bring your computer's model name (from a saved FixMate report, or the sticker underneath).",
        },
    },
    "no_display": {
        "title": "Turns on but black screen",
        "questions": {
            "beeps": "Do you hear beeps, or see a light blinking in a repeating pattern, when it starts?",
            "logo": "Does the manufacturer's logo (HP, Dell, Lenovo…) appear on screen at any point?",
            "faint_picture": "With the room dark, can you see a very faint picture if you shine a phone torch at the screen?",
            "recent_change": "Did this start after a part was added, removed or moved (memory, graphics card), or after cleaning inside?",
            "repair_loop": "Do you see 'Automatic Repair', a blue error screen, or does it keep restarting?",
        },
        "causes": {
            "Memory (RAM) not detected": {
                "prior": 0.35,
                "likelihoods": {"beeps": (0.80, 0.20), "logo": (0.05, 0.95), "faint_picture": (0.05, 0.95), "recent_change": (0.65, 0.35), "repair_loop": (0.03, 0.97)}
            },
            "Screen, cable or graphics problem": {
                "prior": 0.35,
                "likelihoods": {"beeps": (0.25, 0.75), "logo": (0.15, 0.85), "faint_picture": (0.70, 0.30), "recent_change": (0.45, 0.55), "repair_loop": (0.05, 0.95)}
            },
            "Windows won't start (software)": {
                "prior": 0.30,
                "likelihoods": {"beeps": (0.05, 0.95), "logo": (0.95, 0.05), "faint_picture": (0.10, 0.90), "recent_change": (0.15, 0.85), "repair_loop": (0.90, 0.10)}
            },
        },
        "rules": [
            {"when": {"beeps": True}, "message": "Beeps and blinking-light patterns are how the computer reports a hardware fault. Write down the exact pattern (for example 3 long, 2 short)."},
            {"when": {"logo": True}, "message": "The logo appears, so the main hardware is starting; the problem is most likely Windows itself."},
            {"when": {"faint_picture": True}, "message": "A faint picture means the computer is working but the screen's backlight is not."},
        ],
        "actions": {
            "Memory (RAM) not detected": "The computer probably can't find working memory. Search \"<your model> beep code\" or check the maker's manual to confirm what the pattern means. If the memory was recently touched, a technician can reseat it. Always switch off and unplug before anyone opens the case.",
            "Screen, cable or graphics problem": "The computer may be running but the picture isn't reaching you. Desktop: check the monitor is on, try another cable or input, and use the motherboard's video port if there is no graphics card. Laptop: connect a TV or monitor by HDMI; if that shows a picture, the laptop screen or its backlight needs repair.",
            "Windows won't start (software)": "The hardware works, so your files are usually still safe. Let Automatic Repair finish, then open Advanced options and try Startup Repair, then System Restore. If those fail, someone can make a Windows recovery USB on another computer for you.",
        },
    },
}
