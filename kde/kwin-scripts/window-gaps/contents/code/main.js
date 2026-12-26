// Window Gaps for KWin 6
// Adds uniform spacing around quick-tiled / snapped windows (Meta+Left/Right,
// quarters from win11-window-shortcuts) while keeping full-maximized,
// fullscreen, floating, and custom-tiled (win.tile, handled by kwinrc padding)
// windows untouched.

const GAP = 8;
const TOL = 28;
const _applying = new Set();

function approx(a, b) {
    return Math.abs(a - b) <= TOL;
}

function getWorkArea(win) {
    const desktop = (win.desktops && win.desktops.length > 0)
        ? win.desktops[0]
        : workspace.currentDesktop;
    return workspace.clientArea(KWin.MaximizeArea, win.output, desktop);
}

function applyGap(win) {
    if (!win || !win.normalWindow || win.minimized || win.fullScreen) return;
    if (win.move || win.resize) return;
    if (win.maximizeMode !== 0) return; // Keep full/vert/horiz maximized flush
    if (win.tile && win.quickTileMode === 0) return; // Custom tiles already use kwinrc padding

    const id = String(win.internalId);
    if (_applying.has(id)) return;

    const area = getWorkArea(win);
    const g = win.frameGeometry;

    const atLeft   = approx(g.x, area.x);
    const atRight  = approx(g.x + g.width, area.x + area.width);
    const atTop    = approx(g.y, area.y);
    const atBottom = approx(g.y + g.height, area.y + area.height);

    const halfW = approx(g.width, area.width / 2);
    const halfH = approx(g.height, area.height / 2);
    const fullW = approx(g.width, area.width);
    const fullH = approx(g.height, area.height);

    let x1 = null, y1 = null, x2 = null, y2 = null;
    const halfGap = Math.round(GAP / 2);

    if (atLeft && fullH && halfW) {
        x1 = area.x + GAP;
        y1 = area.y + GAP;
        x2 = area.x + Math.round(area.width / 2) - halfGap;
        y2 = area.y + area.height - GAP;
    } else if (atRight && fullH && halfW) {
        x1 = area.x + Math.round(area.width / 2) + halfGap;
        y1 = area.y + GAP;
        x2 = area.x + area.width - GAP;
        y2 = area.y + area.height - GAP;
    } else if (atTop && fullW && halfH) {
        x1 = area.x + GAP;
        y1 = area.y + GAP;
        x2 = area.x + area.width - GAP;
        y2 = area.y + Math.round(area.height / 2) - halfGap;
    } else if (atBottom && fullW && halfH) {
        x1 = area.x + GAP;
        y1 = area.y + Math.round(area.height / 2) + halfGap;
        x2 = area.x + area.width - GAP;
        y2 = area.y + area.height - GAP;
    } else if (atLeft && atTop && halfW && halfH) {
        x1 = area.x + GAP;
        y1 = area.y + GAP;
        x2 = area.x + Math.round(area.width / 2) - halfGap;
        y2 = area.y + Math.round(area.height / 2) - halfGap;
    } else if (atRight && atTop && halfW && halfH) {
        x1 = area.x + Math.round(area.width / 2) + halfGap;
        y1 = area.y + GAP;
        x2 = area.x + area.width - GAP;
        y2 = area.y + Math.round(area.height / 2) - halfGap;
    } else if (atLeft && atBottom && halfW && halfH) {
        x1 = area.x + GAP;
        y1 = area.y + Math.round(area.height / 2) + halfGap;
        x2 = area.x + Math.round(area.width / 2) - halfGap;
        y2 = area.y + area.height - GAP;
    } else if (atRight && atBottom && halfW && halfH) {
        x1 = area.x + Math.round(area.width / 2) + halfGap;
        y1 = area.y + Math.round(area.height / 2) + halfGap;
        x2 = area.x + area.width - GAP;
        y2 = area.y + area.height - GAP;
    } else {
        return;
    }

    const nx = x1;
    const ny = y1;
    const nw = x2 - x1;
    const nh = y2 - y1;

    if (
        Math.abs(g.x - nx) <= 1 &&
        Math.abs(g.y - ny) <= 1 &&
        Math.abs(g.width - nw) <= 1 &&
        Math.abs(g.height - nh) <= 1
    ) {
        return;
    }

    _applying.add(id);
    try {
        win.frameGeometry = { x: nx, y: ny, width: nw, height: nh };
    } finally {
        _applying.delete(id);
    }
}

function connectWindow(win) {
    if (!win || !win.normalWindow) return;
    if (win.quickTileModeChanged) {
        win.quickTileModeChanged.connect(() => applyGap(win));
    }
    if (win.interactiveMoveResizeFinished) {
        win.interactiveMoveResizeFinished.connect(() => applyGap(win));
    }
    if (win.frameGeometryChanged) {
        win.frameGeometryChanged.connect(() => {
            if (!win.move && !win.resize) {
                applyGap(win);
            }
        });
    }
}

workspace.windowList().forEach(connectWindow);
workspace.windowAdded.connect(connectWindow);
workspace.windowList().forEach(applyGap);
