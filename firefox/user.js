// Curated, non-breaking Firefox user.js for Fedora + KDE Wayland + Intel UHD 620.
// Keeps logins, cookies, WebGL, and DRM intact while locking in hardware video
// decoding and disabling telemetry, Pocket, and sponsored content.
// Note: Firefox loads user.js on startup; restart Firefox after installing/editing.

// --- Hardware Video Decode & Wayland Graphics ---
user_pref("gfx.webrender.all", true);
user_pref("media.ffmpeg.vaapi.enabled", true);
user_pref("media.rdd-ffmpeg.enabled", true);
user_pref("media.hardware-video-decoding.force-enabled", true);
user_pref("widget.use-xdg-desktop-portal.file-picker", 1);

// --- Telemetry, Studies & Crash Uploads ---
user_pref("datareporting.healthreport.uploadEnabled", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("toolkit.telemetry.enabled", false);
user_pref("toolkit.telemetry.unified", false);
user_pref("toolkit.telemetry.archive.enabled", false);
user_pref("toolkit.telemetry.newProfilePing.enabled", false);
user_pref("toolkit.telemetry.shutdownPingSender.enabled", false);
user_pref("toolkit.telemetry.updatePing.enabled", false);
user_pref("toolkit.telemetry.bhrPing.enabled", false);
user_pref("toolkit.telemetry.firstShutdownPing.enabled", false);
user_pref("app.shield.optoutstudies.enabled", false);
user_pref("app.normandy.enabled", false);
user_pref("browser.discovery.enabled", false);
user_pref("browser.crashReports.unsubmittedCheck.autoSubmit2", false);

// --- New Tab Cleanup (No Pocket / Sponsored Noise) ---
user_pref("extensions.pocket.enabled", false);
user_pref("browser.newtabpage.activity-stream.feeds.section.topstories", false);
user_pref("browser.newtabpage.activity-stream.showSponsored", false);
user_pref("browser.newtabpage.activity-stream.showSponsoredTopSites", false);
user_pref("browser.newtabpage.activity-stream.feeds.telemetry", false);
user_pref("browser.newtabpage.activity-stream.telemetry", false);
user_pref("browser.urlbar.suggest.quicksuggest.sponsored", false);
user_pref("browser.urlbar.suggest.quicksuggest.nonsponsored", false);

// --- Lightweight Privacy & UX (Site-Safe) ---
user_pref("privacy.trackingprotection.enabled", true);
user_pref("dom.security.https_only_mode", false);
user_pref("browser.aboutConfig.showWarning", false);
user_pref("browser.compactmode.show", true);
