#include "activeglow.h"

#include <core/rect.h>
#include <core/rendertarget.h>
#include <core/renderviewport.h>
#include <effect/effecthandler.h>
#include <effect/effectwindow.h>
#include <opengl/eglcontext.h>
#include <opengl/glplatform.h>
#include <opengl/glshader.h>
#include <opengl/glshadermanager.h>
#include <opengl/glvertexbuffer.h>

#include <KConfigGroup>
#include <KSharedConfig>

#include <QDebug>
#include <QVector2D>
#include <QVector4D>
#include <array>
#include <cmath>
#include <epoxy/gl.h>

namespace KWin
{

KWIN_EFFECT_FACTORY_ENABLED(ActiveGlowEffect, "metadata.json", return true;)

// NOTE: No leading newline before #version — GLSL ES compilers require #version on line 1.
static constexpr const char *kVertGLSL330 =
    "#version 330 core\n"
    "layout(location = 0) in vec2 position;\n"
    "uniform mat4 modelViewProjectionMatrix;\n"
    "out vec2 vPos;\n"
    "void main() {\n"
    "    vPos = position;\n"
    "    gl_Position = modelViewProjectionMatrix * vec4(position, 0.0, 1.0);\n"
    "}\n";

static constexpr const char *kFragGLSL330 =
    "#version 330 core\n"
    "in vec2 vPos;\n"
    "uniform vec4 uRect;\n"
    "uniform vec4 uColor1;\n"
    "uniform vec4 uColor2;\n"
    "uniform float uBorderWidth;\n"
    "uniform float uGlowRadius;\n"
    "uniform float uGlowOpacity;\n"
    "uniform float uCornerRadius;\n"
    "uniform float uOpacity;\n"
    "out vec4 fragColor;\n"
    "float sdRoundRect(vec2 p, vec2 b, float r) {\n"
    "    vec2 q = abs(p) - b + vec2(r);\n"
    "    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;\n"
    "}\n"
    "void main() {\n"
    "    vec2 halfSize = uRect.zw * 0.5;\n"
    "    vec2 center = uRect.xy + halfSize;\n"
    "    float r = clamp(uCornerRadius, 0.0, min(halfSize.x, halfSize.y));\n"
    "    float d = sdRoundRect(vPos - center, halfSize, r);\n"
    "    vec2 norm = clamp((vPos - uRect.xy) / max(uRect.zw, vec2(1.0)), 0.0, 1.0);\n"
    "    float t = clamp(0.5 * (norm.x + norm.y), 0.0, 1.0);\n"
    "    vec3 col = mix(uColor1.rgb, uColor2.rgb, t);\n"
    "    float borderAlpha = smoothstep(-0.75, 0.25, d) * (1.0 - smoothstep(uBorderWidth - 0.5, uBorderWidth + 0.75, d));\n"
    "    float outerDist = max(d - uBorderWidth * 0.5, 0.0);\n"
    "    float glowAlpha = 0.0;\n"
    "    if (d >= 0.0 && uGlowRadius > 0.5) {\n"
    "        float normDist = outerDist / uGlowRadius;\n"
    "        glowAlpha = uGlowOpacity * exp(-2.8 * normDist) * (1.0 - smoothstep(0.75, 1.0, normDist));\n"
    "    }\n"
    "    float a = clamp(max(borderAlpha, glowAlpha) * uOpacity, 0.0, 1.0);\n"
    "    if (a < 0.002) {\n"
    "        discard;\n"
    "    }\n"
    "    fragColor = vec4(col * a, a);\n"
    "}\n";

static constexpr const char *kVertGLES =
    "#version 300 es\n"
    "precision highp float;\n"
    "layout(location = 0) in vec2 position;\n"
    "uniform mat4 modelViewProjectionMatrix;\n"
    "out vec2 vPos;\n"
    "void main() {\n"
    "    vPos = position;\n"
    "    gl_Position = modelViewProjectionMatrix * vec4(position, 0.0, 1.0);\n"
    "}\n";

static constexpr const char *kFragGLES =
    "#version 300 es\n"
    "precision highp float;\n"
    "in vec2 vPos;\n"
    "uniform vec4 uRect;\n"
    "uniform vec4 uColor1;\n"
    "uniform vec4 uColor2;\n"
    "uniform float uBorderWidth;\n"
    "uniform float uGlowRadius;\n"
    "uniform float uGlowOpacity;\n"
    "uniform float uCornerRadius;\n"
    "uniform float uOpacity;\n"
    "out vec4 fragColor;\n"
    "float sdRoundRect(vec2 p, vec2 b, float r) {\n"
    "    vec2 q = abs(p) - b + vec2(r);\n"
    "    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;\n"
    "}\n"
    "void main() {\n"
    "    vec2 halfSize = uRect.zw * 0.5;\n"
    "    vec2 center = uRect.xy + halfSize;\n"
    "    float r = clamp(uCornerRadius, 0.0, min(halfSize.x, halfSize.y));\n"
    "    float d = sdRoundRect(vPos - center, halfSize, r);\n"
    "    vec2 norm = clamp((vPos - uRect.xy) / max(uRect.zw, vec2(1.0)), 0.0, 1.0);\n"
    "    float t = clamp(0.5 * (norm.x + norm.y), 0.0, 1.0);\n"
    "    vec3 col = mix(uColor1.rgb, uColor2.rgb, t);\n"
    "    float borderAlpha = smoothstep(-0.75, 0.25, d) * (1.0 - smoothstep(uBorderWidth - 0.5, uBorderWidth + 0.75, d));\n"
    "    float outerDist = max(d - uBorderWidth * 0.5, 0.0);\n"
    "    float glowAlpha = 0.0;\n"
    "    if (d >= 0.0 && uGlowRadius > 0.5) {\n"
    "        float normDist = outerDist / uGlowRadius;\n"
    "        glowAlpha = uGlowOpacity * exp(-2.8 * normDist) * (1.0 - smoothstep(0.75, 1.0, normDist));\n"
    "    }\n"
    "    float a = clamp(max(borderAlpha, glowAlpha) * uOpacity, 0.0, 1.0);\n"
    "    if (a < 0.002) {\n"
    "        discard;\n"
    "    }\n"
    "    fragColor = vec4(col * a, a);\n"
    "}\n";

ActiveGlowEffect::ActiveGlowEffect()
{
    loadConfig();
    m_lastActive = effects->activeWindow();

    connect(effects, &EffectsHandler::windowActivated, this, [this](EffectWindow *w) {
        if (m_lastActive) {
            repaintGlow(m_lastActive);
        }
        m_lastActive = w;
        if (m_lastActive) {
            repaintGlow(m_lastActive);
        }
    });
    auto connectWin = [this](EffectWindow *w) {
        if (!w || !w->isNormalWindow()) {
            return;
        }
        connect(w, &EffectWindow::windowFrameGeometryChanged, this, [this](EffectWindow *win, const RectF &oldGeo) {
            if (win == effects->activeWindow()) {
                const double pad = m_glowRadius + m_borderWidth + 4.0;
                effects->addRepaint(oldGeo.adjusted(-pad, -pad, pad, pad));
                repaintGlow(win);
            }
        });
        connect(w, &EffectWindow::windowMaximizedStateChanged, this, [this](EffectWindow *win, bool h, bool v) {
            if (h && v) {
                m_maximized.insert(win);
            } else {
                m_maximized.remove(win);
            }
            repaintGlow(win);
        });
    };

    for (EffectWindow *w : effects->stackingOrder()) {
        connectWin(w);
    }
    connect(effects, &EffectsHandler::windowAdded, this, connectWin);
    connect(effects, &EffectsHandler::windowDeleted, this, [this](EffectWindow *w) {
        m_maximized.remove(w);
        if (m_lastActive == w) {
            m_lastActive = nullptr;
        }
    });

    if (m_lastActive) {
        repaintGlow(m_lastActive);
    }
}

ActiveGlowEffect::~ActiveGlowEffect() = default;

void ActiveGlowEffect::loadConfig()
{
    const KConfigGroup cg = KSharedConfig::openConfig(QStringLiteral("kwinrc"))->group(QStringLiteral("Effect-activeglow"));
    const QColor c1(cg.readEntry(QStringLiteral("BorderColor"), QStringLiteral("#2dd4bf")));
    const QColor c2(cg.readEntry(QStringLiteral("BorderColor2"), QStringLiteral("#5eead4")));
    if (c1.isValid()) {
        m_borderColor1 = c1;
    }
    if (c2.isValid()) {
        m_borderColor2 = c2;
    }
    m_borderWidth = static_cast<float>(cg.readEntry(QStringLiteral("BorderWidth"), 2.0));
    m_glowRadius = static_cast<float>(cg.readEntry(QStringLiteral("GlowRadius"), 14.0));
    m_glowOpacity = static_cast<float>(cg.readEntry(QStringLiteral("GlowOpacity"), 0.55));
    m_cornerRadius = static_cast<float>(cg.readEntry(QStringLiteral("CornerRadius"), 8.0));
}

void ActiveGlowEffect::reconfigure(ReconfigureFlags)
{
    KSharedConfig::openConfig(QStringLiteral("kwinrc"))->reparseConfiguration();
    loadConfig();
    if (auto *w = effects->activeWindow()) {
        repaintGlow(w);
    }
}

bool ActiveGlowEffect::isActive() const
{
    return effects->activeWindow() != nullptr;
}

int ActiveGlowEffect::requestedEffectChainPosition() const
{
    return 80;
}

void ActiveGlowEffect::prePaintScreen(ScreenPrePaintData &data)
{
    if (data.paint != Region::infinite() && !data.paint.isEmpty()) {
        EffectWindow *w = effects->activeWindow();
        if (shouldGlow(w)) {
            const double pad = m_glowRadius + m_borderWidth + 4.0;
            const RectF frame = w->frameGeometry();
            const Rect outer = frame.adjusted(-pad, -pad, pad, pad).toAlignedRect();
            const Rect inner = frame.adjusted(pad, pad, -pad, -pad).toRect();
            const Region ring = inner.isValid() ? (Region(outer) - Region(inner)) : Region(outer);
            if (data.paint.intersects(ring)) {
                data.paint |= ring;
            }
        }
    }
    effects->prePaintScreen(data);
}

bool ActiveGlowEffect::paintScreen(const RenderTarget &renderTarget,
                                   const RenderViewport &viewport,
                                   int mask,
                                   const Region &deviceRegion,
                                   LogicalOutput *screen)
{
    const bool prevInPaintScreen = m_inPaintScreen;
    const Region prevRegion = m_screenDeviceRegion;
    m_inPaintScreen = true;
    m_screenDeviceRegion = deviceRegion;
    const bool drawn = effects->paintScreen(renderTarget, viewport, mask, deviceRegion, screen);
    m_screenDeviceRegion = prevRegion;
    m_inPaintScreen = prevInPaintScreen;
    return drawn;
}

bool ActiveGlowEffect::shouldGlow(const EffectWindow *w) const
{
    if (!w || w != effects->activeWindow()) {
        return false;
    }
    if (!w->isNormalWindow()) {
        return false;
    }
    if (w->isDeleted() || w->isHidden() || w->isMinimized() || w->isFullScreen()
        || w->isDesktop() || w->isDock() || w->isSpecialWindow() || w->isPopupWindow()
        || w->isOnScreenDisplay() || w->isNotification() || w->isSkipSwitcher()
        || w->opacity() <= 0.01) {
        return false;
    }
    if (w->windowClass().contains(QLatin1String("xwaylandvideobridge"), Qt::CaseInsensitive)) {
        return false;
    }
    if (m_maximized.contains(const_cast<EffectWindow *>(w))) {
        return false;
    }
    return true;
}

void ActiveGlowEffect::repaintGlow(EffectWindow *w) const
{
    if (!w) {
        return;
    }
    const double pad = m_glowRadius + m_borderWidth + 4.0;
    effects->addRepaint(w->frameGeometry().adjusted(-pad, -pad, pad, pad));
}

bool ActiveGlowEffect::ensureShader()
{
    if (m_shader) {
        return true;
    }
    if (m_shaderFailed) {
        return false;
    }
    EglContext *ctx = EglContext::currentContext();
    if (!ctx) {
        return false;
    }
    const bool gles = !epoxy_is_desktop_gl();
    m_shader = ctx->shaderManager()->loadShaderFromCode(
        QByteArray(gles ? kVertGLES : kVertGLSL330),
        QByteArray(gles ? kFragGLES : kFragGLSL330)
    );
    if (!m_shader) {
        qWarning() << "kwin_active_glow: shader compilation/linking failed (gles=" << gles << ")";
        m_shaderFailed = true;
        return false;
    }
    const int posLoc = m_shader->attributeLocation("position");
    if (posLoc != VA_Position) {
        qWarning() << "kwin_active_glow: unexpected 'position' attribute location:" << posLoc;
    }
    qInfo() << "kwin_active_glow: shader ready (gles=" << gles << ", posLoc=" << posLoc
            << ", colors=" << m_borderColor1.name() << m_borderColor2.name() << ")";
    return true;
}

bool ActiveGlowEffect::paintWindow(const RenderTarget &renderTarget,
                                   const RenderViewport &viewport,
                                   EffectWindow *w,
                                   int mask,
                                   const Region &deviceRegion,
                                   WindowPaintData &data)
{
    const bool drawn = effects->paintWindow(renderTarget, viewport, w, mask, deviceRegion, data);

    if (!shouldGlow(w) || (mask & PAINT_WINDOW_TRANSFORMED) || data.opacity() <= 0.01 || !ensureShader()) {
        return drawn;
    }

    const float scale = static_cast<float>(viewport.scale());
    // viewport.projectionMatrix() expects top-down device coordinates (ortho of scaledRenderRect),
    // NOT mapToRenderTarget() which also translates and Y-flips for OpenGL FBO targets.
    const RectF g = viewport.mapToDeviceCoordinates(w->frameGeometry());
    const float borderWidth = m_borderWidth * scale;
    const float glowRadius = m_glowRadius * scale;
    const float cornerRadius = m_cornerRadius * scale;
    const float pad = glowRadius + borderWidth + 2.0f;
    const float x1 = static_cast<float>(g.x()) - pad;
    const float y1 = static_cast<float>(g.y()) - pad;
    const float x2 = static_cast<float>(g.x() + g.width()) + pad;
    const float y2 = static_cast<float>(g.y() + g.height()) + pad;

    const Rect scaledRender = viewport.scaledRenderRect();
    const int targetH = renderTarget.size().height();
    const QPoint renderOffset = viewport.renderOffset();
    const Region &activeClip = m_inPaintScreen ? m_screenDeviceRegion : deviceRegion;
    const Rect outerBounds(static_cast<int>(std::floor(x1)),
                           static_cast<int>(std::floor(y1)),
                           static_cast<int>(std::ceil(x2)) - static_cast<int>(std::floor(x1)),
                           static_cast<int>(std::ceil(y2)) - static_cast<int>(std::floor(y1)));
    const bool infiniteClip = (activeClip == Region::infinite());
    const Region clipRegion = infiniteClip ? Region(outerBounds.intersected(scaledRender))
                                           : (activeClip & Region(outerBounds.intersected(scaledRender)));

    if (!m_loggedPaint) {
        m_loggedPaint = true;
        qInfo() << "kwin_active_glow: first paintWindow cls=" << w->windowClass()
                << "logical=" << w->frameGeometry()
                << "device=" << g << "scale=" << scale
                << "renderTargetSize=" << renderTarget.size()
                << "scaledRenderRect=" << scaledRender
                << "renderOffset=" << renderOffset
                << "deviceRegionBounds=" << deviceRegion.boundingRect()
                << "screenRegionBounds=" << (infiniteClip ? Rect() : m_screenDeviceRegion.boundingRect())
                << "infinite=" << infiniteClip
                << "clipBounds=" << clipRegion.boundingRect();
    }

    if (clipRegion.isEmpty()) {
        return drawn;
    }

    EglContext *ctx = EglContext::currentContext();
    ShaderManager *sm = ctx->shaderManager();

    const GLboolean blendWasEnabled = glIsEnabled(GL_BLEND);
    const GLboolean depthWasEnabled = glIsEnabled(GL_DEPTH_TEST);
    const GLboolean cullWasEnabled = glIsEnabled(GL_CULL_FACE);
    GLint prevSrcRgb = GL_ONE, prevDstRgb = GL_ONE_MINUS_SRC_ALPHA;
    GLint prevSrcA = GL_ONE, prevDstA = GL_ONE_MINUS_SRC_ALPHA;
    glGetIntegerv(GL_BLEND_SRC_RGB, &prevSrcRgb);
    glGetIntegerv(GL_BLEND_DST_RGB, &prevDstRgb);
    glGetIntegerv(GL_BLEND_SRC_ALPHA, &prevSrcA);
    glGetIntegerv(GL_BLEND_DST_ALPHA, &prevDstA);

    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    if (depthWasEnabled) {
        glDisable(GL_DEPTH_TEST);
    }
    if (cullWasEnabled) {
        glDisable(GL_CULL_FACE);
    }

    sm->pushShader(m_shader.get());
    m_shader->setUniform("modelViewProjectionMatrix", viewport.projectionMatrix());
    m_shader->setUniform("uRect", QVector4D(static_cast<float>(g.x()),
                                            static_cast<float>(g.y()),
                                            static_cast<float>(g.width()),
                                            static_cast<float>(g.height())));
    m_shader->setUniform("uColor1", QVector4D(m_borderColor1.redF(),
                                              m_borderColor1.greenF(),
                                              m_borderColor1.blueF(),
                                              1.0f));
    m_shader->setUniform("uColor2", QVector4D(m_borderColor2.redF(),
                                              m_borderColor2.greenF(),
                                              m_borderColor2.blueF(),
                                              1.0f));
    m_shader->setUniform("uBorderWidth", borderWidth);
    m_shader->setUniform("uGlowRadius", glowRadius);
    m_shader->setUniform("uGlowOpacity", m_glowOpacity);
    m_shader->setUniform("uCornerRadius", cornerRadius);
    m_shader->setUniform("uOpacity", static_cast<float>(data.opacity()));

    const std::array<QVector2D, 6> verts = {
        QVector2D(x1, y1), QVector2D(x2, y1), QVector2D(x2, y2),
        QVector2D(x1, y1), QVector2D(x2, y2), QVector2D(x1, y2),
    };

    GLVertexBuffer *vbo = GLVertexBuffer::streamingBuffer();
    vbo->reset();
    vbo->setVertices(verts);
    vbo->bindArrays();
    const GLboolean scissorWasEnabled = glIsEnabled(GL_SCISSOR_TEST);
    GLint prevScissor[4] = {0, 0, 0, 0};
    if (scissorWasEnabled) {
        glGetIntegerv(GL_SCISSOR_BOX, prevScissor);
    }
    glEnable(GL_SCISSOR_TEST);
    // Apply OpenGL bottom-up glScissor explicitly instead of GLVertexBuffer::render(region, ..., true),
    // which does not flip top-down deviceRegion Y coordinates against renderTarget height.
    for (const Rect &r : clipRegion.rects()) {
        const Rect cr = r.intersected(scaledRender);
        if (cr.isEmpty()) {
            continue;
        }
        const int sx = cr.x() - scaledRender.x() + renderOffset.x();
        const int sy = targetH - (cr.y() - scaledRender.y() + renderOffset.y() + cr.height());
        glScissor(sx, sy, cr.width(), cr.height());
        vbo->render(GL_TRIANGLES);
    }
    if (scissorWasEnabled) {
        glScissor(prevScissor[0], prevScissor[1], prevScissor[2], prevScissor[3]);
    } else {
        glDisable(GL_SCISSOR_TEST);
    }
    vbo->unbindArrays();

    sm->popShader();

    if (cullWasEnabled) {
        glEnable(GL_CULL_FACE);
    }
    if (depthWasEnabled) {
        glEnable(GL_DEPTH_TEST);
    }
    glBlendFuncSeparate(prevSrcRgb, prevDstRgb, prevSrcA, prevDstA);
    if (!blendWasEnabled) {
        glDisable(GL_BLEND);
    }

    return drawn;
}

} // namespace KWin

#include "activeglow.moc"
