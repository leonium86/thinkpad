#pragma once

#include <effect/effect.h>

#include <QColor>
#include <QSet>
#include <memory>

namespace KWin
{

class GLShader;

class ActiveGlowEffect : public Effect
{
    Q_OBJECT

public:
    ActiveGlowEffect();
    ~ActiveGlowEffect() override;

    void reconfigure(ReconfigureFlags flags) override;
    bool isActive() const override;
    int requestedEffectChainPosition() const override;

    void prePaintScreen(ScreenPrePaintData &data) override;
    bool paintScreen(const RenderTarget &renderTarget,
                     const RenderViewport &viewport,
                     int mask,
                     const Region &deviceRegion,
                     LogicalOutput *screen) override;
    bool paintWindow(const RenderTarget &renderTarget,
                     const RenderViewport &viewport,
                     EffectWindow *w,
                     int mask,
                     const Region &deviceRegion,
                     WindowPaintData &data) override;

private:
    bool shouldGlow(const EffectWindow *w) const;
    void repaintGlow(EffectWindow *w) const;
    bool ensureShader();
    void loadConfig();

    std::unique_ptr<GLShader> m_shader;
    bool m_shaderFailed = false;
    bool m_loggedPaint = false;
    bool m_inPaintScreen = false;
    Region m_screenDeviceRegion;

    QColor m_borderColor1 = QColor(QStringLiteral("#2dd4bf"));
    QColor m_borderColor2 = QColor(QStringLiteral("#5eead4"));
    float m_borderWidth = 2.0f;
    float m_glowRadius = 14.0f;
    float m_glowOpacity = 0.55f;
    float m_cornerRadius = 8.0f;

    EffectWindow *m_lastActive = nullptr;
    QSet<EffectWindow *> m_maximized;
};

} // namespace KWin
