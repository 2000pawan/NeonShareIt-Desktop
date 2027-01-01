# NeonShareIt – Share Files and Text Between Android and Windows

Send photos, videos, PDFs, any other file and copied text between your phone and laptop over local Wi-Fi. No cable, account or cloud needed.

## Download

| Device | Download | Needs |
|---|---|---|
| Android phone | [**NeonShareIT.apk**](https://github.com/2000pawan/NeonShareIT-Android-APP/releases/download/android-v1.0.0/NeonShareIT.apk) | Android 10 or newer |
| Windows laptop | [**NeonShareIt.exe**](https://github.com/2000pawan/NeonShareIt-Desktop/releases/download/windows-v1.0.0/NeonShareIt.exe) | Windows 10 or 11 |

You need **both** apps.

## Screens
*Illustrations with example values. Your screens may look slightly different.*

**Windows**

<img src="docs/desktop1.png" width="600" alt="Illustration of the Windows app">

**Android**

<img src="docs/android2.png" width="280" alt="Illustration of the Android app">
<img src="docs/android1.png" width="280" alt="Illustration of the Android app">

## How It Works

```mermaid
flowchart LR
    P[Android phone] -- "Files and text, with PIN" --> L[Windows laptop]
    L -- "Phone collects waiting items" --> P
```

The laptop app runs a small server on your local network. The phone connects to it using the laptop's IP address and a 6-digit PIN. Phone items are sent straight to the laptop. Laptop items wait in a queue, and the open phone app checks for them every 1.5 seconds.

## Install

**Phone**
1. Tap the APK link above on your phone.
2. Open the downloaded file. If asked, allow installation from that source.

**Laptop**
1. Click the EXE link above. It runs directly, with nothing to install.
2. Double-click it. If Windows warns you, choose **More info → Run anyway**.
3. When the firewall asks, allow it on **Private networks**.

## Connect

1. Put both devices on the same Wi-Fi, or connect the laptop to the phone's hotspot.
2. Open NeonShareIt on the laptop and note the **IP** and **PIN**. If several IPs appear, use the Wi-Fi one.
3. Open the phone app, enter both and tap **Save and connect**.
4. Wait for **● Connected**.

## Share

| To do this | Steps |
|---|---|
| Send files from phone | Tap **Send files**, or choose **Share → NeonShareIt** in another app |
| Send text from phone | Type or tap **Paste**, then tap **Send text** |
| Send files from laptop | Click **Send files** with the phone app open |
| Send text from laptop | Type it and click **Send text**, or click **Send clipboard** |

Received files are in `Downloads/NeonShareIt` on both devices. Received text is copied to the clipboard automatically.

Closing the laptop window only minimises it. Click **Exit app** to quit.

## Troubleshooting

| Problem | Fix |
|---|---|
| Phone shows Offline | Check Wi-Fi, IP and firewall. Turn off VPNs. Guest Wi-Fi may block devices from seeing each other. |
| Wrong PIN | Enter the PIN shown on the laptop. After 10 wrong tries, restart the laptop app. |
| Phone does not receive | Keep the phone app open and check that it says Connected. |
| Port 8765 is busy | NeonShareIt is already open. Check the taskbar. |
| Transfer stopped | Reconnect and send the file again. |

## Safety
Transfers are **not encrypted**. Use only a network you trust, and do not share your PIN.

## Contact
**Pawan Yadav** · yaduvanshi2000pawan@gmail.com · [GitHub](https://github.com/2000pawan) · [LinkedIn](https://linkedin.com/in/2000pawanyadav) · [Linktree](https://linktr.ee/2000yadav22)

© 2026 All rights reserved by Pawan Yadav
