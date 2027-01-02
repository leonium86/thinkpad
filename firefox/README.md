# Firefox Profile Defaults (`firefox/`)

Curated, site-safe [`user.js`](user.js) for Fedora + KDE Wayland + Intel UHD 620:
- Ensures **VA-API hardware video decoding** and **KDE XDG file picker** portal.
- Disables Mozilla telemetry, studies, Pocket, and sponsored New Tab/URL-bar items.
- Leaves logins, cookies, WebGL, and DRM untouched.

## Install

Copy (or symlink) `user.js` into your active Firefox profile directory (shown in `about:profiles`), then restart Firefox:

```bash
# Modern Fedora (XDG path)
cp ~/thinkpad/firefox/user.js ~/.config/mozilla/firefox/<profile>.default-release/user.js

# Legacy path
cp ~/thinkpad/firefox/user.js ~/.mozilla/firefox/<profile>.default-release/user.js
```
