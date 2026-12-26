#include "activeglow.h"

#include <core/rect.h>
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

#include <QVector2D>
#include <QVector4D>
#include <epoxy/gl.h>

namespace KWin
{

KWIN_EFFECT_FACTORY_ENABLED(ActiveGlowEffect, "metadata.json", return true;)

static constexpr const char *kVertGLSL140 = R"(
#version 140
in vec2 position;
in vec2 texcoord;
uniform mat4 modelViewProjectionMatrix;
out vec2 vPos;
void main() {
    vPos = position;
    gl_Position = modelViewProjectionMatrix * vec4(position, 0.0, 1.0);
}
)";

static constexpr const char *kFragGLSL140 = R"(
#version 140
in vec2 vPos;
uniform vec4 uRect;          // x, y, w, h (logical coords)
uniform vec4 uColor1;        // primary (premultiplied-friendly rgba)
uniform vec4 uColor2;        // secondary
uniform float uBorderWidth;
uniform float uGlowRadius;
uniform float uGlowOpacity;
uniform float uCornerRadius;
out vec4 fragColor;

float sdRoundRect(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + vec2(r);
    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;
}

void main() {
    vec2 halfSize = uRect.zw * 0.5;
    vec2 center = uRect.xy + halfSize;
    float r = clamp(uCornerRadius, 0.0, min(halfSize.x, halfSize.y));
    float d = sdRoundRect(vPos - center, halfSize, r);

    // Subtle diagonal gradient between PRIMARY and SECONDARY
    vec2 norm = clamp((vPos - uRect.xy) / max(uRect.zw, vec2(1.0)), 0.0, 1.0);
    float t = clamp(0.5 * (norm.x + norm.y), 0.0, 1.0);
    vec3 col = mix(uColor1.rgb, uColor2.rgb, t);

    // Crisp anti-aliased border ring just outside the window edge
    float borderAlpha = smoothstep(-1.0, 0.0, d) * (1.0 - smoothstep(uBorderWidth - 0.5, uBorderWidth + 0.75, d));

    // Soft exponential outer glow halo outside the border
    float outerDist = max(d - uBorderWidth * 0.5, 0.0);
    float glowAlpha = 0.0;
    if (d >= -0.5 && uGlowRadius > 0.5) {
        float normDist = outerDist / uGlowRadius;
        glowAlpha = uGlowOpacity * exp(-2.8 * normDist) * (1.0 - smoothstep(0.75, 1.0, normDist));
    }

    float a = clamp(max(borderAlpha, glowAlpha), 0.0, 1.0);
    if (a < 0.002) {
        discard;
    }
    // Premultiplied alpha output
    fragColor = vec4(col * a, a);
}
)";

static constexpr const char *kVertGLES = R"(
#version 300 es
precision highp float;
in vec2 position;
in vec2 texcoord;
uniform mat4 modelViewProjectionMatrix;
out vec2 vPos;
void main() {
    vPos = position;
    gl_Position = modelViewProjectionMatrix * vec4(position, 0.0, 1.0);
}
)";

static constexpr const char *kFragGLES = R"(
#version 300 es
precision highp float;
in vec2 vPos;
uniform vec4 uRect;
uniform vec4 uColor1;
uniform vec4 uColor2;
uniform float uBorderWidth;
uniform float uGlowRadius;
uniform float uGlowOpacity;
uniform float uCornerRadius;
out vec4 fragColor;

float sdRoundRect(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + vec2(r);
    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;
}

void main() {
    vec2 halfSize = uRect.zw * 0.5;
    vec2 center = uRect.xy + halfSize;
    float r = clamp(uCornerRadius, 0.0, min(halfSize.x, halfSize.y));
    float d = sdRoundRect(vPos - center, halfSize, r);

    vec2 norm = clamp((vPos - uRect.xy) / max(uRect.zw, vec2(1.0)), 0.0, 1.0);
    float t = clamp(0.5 * (norm.x + norm.y), 0.0, 1.0);
    vec3 col = mix(uColor1.rgb, uColor2.rgb, t);

    float borderAlpha = smoothstep(-1.0, 0.0, d) * (1.0 - smoothstep(uBorderWidth - 0.5, uBorderWidth + 0.75, d));

    float outerDist = max(d - uBorderWidth * 0.5, 0.0);
    float glowAlpha = 0.0;
    if (d >= -0.5 && uGlowRadius > 0.5) {
        float normDist = outerDist / uGlowRadius;
        glowAlpha = uGlowOpacity * exp(-2.8 * normDist) * (1.0 - smoothstep(0.75, 1.0, normDist));
    }

    float a = clamp(max(borderAlpha, glowAlpha), 0.0, 1.0);
    if (a < 0.002) {
        discard;
    }
    fragColor = vec4(col * a, a);
}
)";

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

bool ActiveGlowEffect::shouldGlow(const EffectWindow *w) const
{
    if (!w || w != effects->activeWindow()) {
        return false;
    }
    if (!w->isNormalWindow()) {
        return false;
    }
    if (w->isMinimized() || w->isFullScreen() || w->isDesktop() || w->isDock()
        || w->isSpecialWindow() || w->isPopupWindow() || w->isOnScreenDisplay()
        || w->isNotification()) {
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
        QByteArray(gles ? kVertGLES : kVertGLSL140),
        QByteArray(gles ? kFragGLES : kFragGLSL140)
    );
    if (!m_shader) {
        m_shaderFailed = true;
        return false;
    }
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

    if (!shouldGlow(w) || !ensureShader()) {
        return drawn;
    }

    const RectF g = w->frameGeometry();
    const float pad = m_glowRadius + m_borderWidth + 2.0f;
    const float x1 = static_cast<float>(g.x()) - pad;
    const float y1 = static_cast<float>(g.y()) - pad;
    const float x2 = static_cast<float>(g.x() + g.width()) + pad;
    const float y2 = static_cast<float>(g.y() + g.height()) + pad;

    EglContext *ctx = EglContext::currentContext();
    ShaderManager *sm = ctx->shaderManager();

    GLboolean blendWasEnabled = glIsEnabled(GL_BLEND);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);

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
    m_shader->setUniform("uBorderWidth", m_borderWidth);
    m_shader->setUniform("uGlowRadius", m_glowRadius);
    m_shader->setUniform("uGlowOpacity", m_glowOpacity);
    m_shader->setUniform("uCornerRadius", m_cornerRadius);

    GLVertexBuffer *vbo = GLVertexBuffer::streamingBuffer();
    vbo->reset();
    static constexpr GLVertexAttrib layout[] = {
        {VA_Position, 2, GL_FLOAT, offsetof(GLVertex2D, position)},
        {VA_TexCoord, 2, GL_FLOAT, offsetof(GLVertex2D, texcoord)},
    };
    vbo->setAttribLayout(std::span(layout, 2), sizeof(GLVertex2D));

    if (auto map = vbo->map<GLVertex2D>(6)) {
        auto &verts = *map;
        verts[0] = {QVector2D(x1, y1), QVector2D(0.0f, 0.0f)};
        verts[1] = {QVector2D(x2, y1), QVector2D(1.0f, 0.0f)};
        verts[2] = {QVector2D(x2, y2), QVector2D(1.0f, 1.0f)};
        verts[3] = {QVector2D(x1, y1), QVector2D(0.0f, 0.0f)};
        verts[4] = {QVector2D(x2, y2), QVector2D(1.0f, 1.0f)};
        verts[5] = {QVector2D(x1, y2), QVector2D(0.0f, 1.0f)};
        vbo->unmap();
        vbo->bindArrays();
        vbo->render(GL_TRIANGLES);
        vbo->unbindArrays();
    }

    sm->popShader();

    if (!blendWasEnabled) {
        glDisable(GL_BLEND);
    }

    return drawn;
}

} // namespace KWin

#include "activeglow.moc"
