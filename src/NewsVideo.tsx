import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface SceneItem {
  tag: string;
  title: string;
  body: string;
}

export interface NewsVideoProps {
  channelName: string;
  badge: string;
  hook: string;
  scenes: SceneItem[];
  source: string;
  fps: number;
  durationInFrames: number;
  hookFrames: number;
  sceneDurations: number[];
}

const FONT_FAMILY = "'Noto Sans Arabic', 'Noto Sans', sans-serif";

const HookScene: React.FC<{ hook: string; durationInFrames: number }> = ({
  hook,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const enter = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 110, mass: 0.9 },
  });

  const fadeIn = interpolate(frame, [0, 12], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 12, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const opacity = Math.min(fadeIn, fadeOut);
  const translateY = interpolate(enter, [0, 1], [44, 0]);
  const barWidth = interpolate(enter, [0, 1], [0, 260]);

  return (
    <AbsoluteFill
      style={{
        justifyContent: "center",
        alignItems: "center",
        paddingLeft: 78,
        paddingRight: 78,
        opacity,
      }}
    >
      <div
        style={{
          width: "100%",
          padding: "56px 48px",
          borderRadius: 36,
          background: "rgba(18, 22, 30, 0.72)",
          border: "1px solid rgba(255, 255, 255, 0.12)",
          backdropFilter: "blur(18px)",
          WebkitBackdropFilter: "blur(18px)",
          boxShadow: "0 24px 80px rgba(0, 0, 0, 0.55)",
          transform: `translateY(${translateY}px)`,
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          direction: "rtl",
        }}
      >
        <div
          style={{
            width: barWidth,
            height: 8,
            borderRadius: 999,
            background: "linear-gradient(90deg, #00E5D1 0%, #E11D48 100%)",
            marginBottom: 34,
          }}
        />
        <div
          style={{
            fontFamily: FONT_FAMILY,
            fontSize: 64,
            fontWeight: 800,
            lineHeight: 1.38,
            color: "#F8FAFC",
            direction: "rtl",
            unicodeBidi: "plaintext",
            textAlign: "right",
          }}
        >
          {hook}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const ContentScene: React.FC<{
  scene: SceneItem;
  durationInFrames: number;
}> = ({ scene, durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const enter = spring({
    frame,
    fps,
    config: { damping: 15, stiffness: 115, mass: 0.9 },
  });

  const fadeIn = interpolate(frame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const opacity = Math.min(fadeIn, fadeOut);
  const translateY = interpolate(enter, [0, 1], [40, 0]);

  return (
    <AbsoluteFill
      style={{
        justifyContent: "center",
        alignItems: "center",
        paddingLeft: 78,
        paddingRight: 78,
        opacity,
      }}
    >
      <div
        style={{
          width: "100%",
          padding: "52px 46px",
          borderRadius: 36,
          background: "rgba(18, 22, 30, 0.72)",
          border: "1px solid rgba(255, 255, 255, 0.12)",
          backdropFilter: "blur(18px)",
          WebkitBackdropFilter: "blur(18px)",
          boxShadow: "0 24px 80px rgba(0, 0, 0, 0.55)",
          transform: `translateY(${translateY}px)`,
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          gap: 24,
          direction: "rtl",
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "8px 22px",
            borderRadius: 999,
            background: "rgba(0, 229, 209, 0.14)",
            border: "1px solid rgba(0, 229, 209, 0.45)",
            color: "#00E5D1",
            fontFamily: FONT_FAMILY,
            fontSize: 30,
            fontWeight: 700,
            letterSpacing: 1,
          }}
        >
          {scene.tag}
        </div>

        <div
          style={{
            fontFamily: FONT_FAMILY,
            fontSize: 54,
            fontWeight: 800,
            lineHeight: 1.32,
            color: "#FFFFFF",
            direction: "rtl",
            unicodeBidi: "plaintext",
            textAlign: "right",
          }}
        >
          {scene.title}
        </div>

        <div
          style={{
            fontFamily: FONT_FAMILY,
            fontSize: 40,
            fontWeight: 500,
            lineHeight: 1.55,
            color: "#CBD5E1",
            direction: "rtl",
            unicodeBidi: "plaintext",
            textAlign: "right",
          }}
        >
          {scene.body}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const NewsVideo: React.FC<NewsVideoProps> = ({
  channelName,
  badge,
  hook,
  scenes,
  source,
  durationInFrames,
  hookFrames,
  sceneDurations,
}) => {
  const frame = useCurrentFrame();

  const glow1X = interpolate(frame, [0, durationInFrames], [-120, 140]);
  const glow1Y = interpolate(frame, [0, durationInFrames], [-80, 100]);
  const glow2X = interpolate(frame, [0, durationInFrames], [120, -100]);
  const glow2Y = interpolate(frame, [0, durationInFrames], [100, -90]);

  const progressPct = Math.min(
    100,
    Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100)
  );

  let currentStart = hookFrames;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#08090C",
        overflow: "hidden",
        fontFamily: FONT_FAMILY,
      }}
    >
      <Audio src={staticFile("voice.mp3")} />

      {/* Subtle dot grid */}
      <AbsoluteFill
        style={{
          backgroundImage:
            "radial-gradient(rgba(255, 255, 255, 0.08) 1.5px, transparent 1.5px)",
          backgroundSize: "38px 38px",
          opacity: 0.55,
        }}
      />

      {/* Ambient turquoise glow */}
      <div
        style={{
          position: "absolute",
          top: 180 + glow1Y,
          right: -140 + glow1X,
          width: 680,
          height: 680,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(0, 229, 209, 0.22) 0%, rgba(0, 229, 209, 0) 70%)",
          filter: "blur(40px)",
        }}
      />

      {/* Ambient crimson glow */}
      <div
        style={{
          position: "absolute",
          bottom: 220 + glow2Y,
          left: -140 + glow2X,
          width: 700,
          height: 700,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(225, 29, 72, 0.20) 0%, rgba(225, 29, 72, 0) 70%)",
          filter: "blur(44px)",
        }}
      />

      {/* Top Header (TikTok Safe Zone) */}
      <div
        style={{
          position: "absolute",
          top: 120,
          left: 78,
          right: 78,
          display: "flex",
          flexDirection: "row",
          justifyContent: "space-between",
          alignItems: "center",
          direction: "rtl",
        }}
      >
        <div
          style={{
            padding: "10px 24px",
            borderRadius: 999,
            background: "rgba(255, 255, 255, 0.08)",
            border: "1px solid rgba(255, 255, 255, 0.14)",
            backdropFilter: "blur(18px)",
            WebkitBackdropFilter: "blur(18px)",
            color: "#F1F5F9",
            fontSize: 28,
            fontWeight: 700,
            direction: "rtl",
            unicodeBidi: "plaintext",
          }}
        >
          {badge}
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "row",
            alignItems: "center",
            gap: 14,
            direction: "ltr",
          }}
        >
          <div
            style={{
              width: 14,
              height: 14,
              borderRadius: "50%",
              backgroundColor: "#00E5D1",
              boxShadow: "0 0 18px #00E5D1",
            }}
          />
          <span
            style={{
              color: "#FFFFFF",
              fontSize: 32,
              fontWeight: 800,
              letterSpacing: 3,
            }}
          >
            {channelName}
          </span>
        </div>
      </div>

      {/* Main Sequences */}
      <Sequence from={0} durationInFrames={hookFrames}>
        <HookScene hook={hook} durationInFrames={hookFrames} />
      </Sequence>

      {scenes.slice(0, 3).map((scene, idx) => {
        const dur = sceneDurations[idx] || 90;
        const from = currentStart;
        currentStart += dur;
        return (
          <Sequence key={scene.tag + idx} from={from} durationInFrames={dur}>
            <ContentScene scene={scene} durationInFrames={dur} />
          </Sequence>
        );
      })}

      {/* Bottom Footer & Progress Bar (TikTok Safe Zone) */}
      <div
        style={{
          position: "absolute",
          bottom: 210,
          left: 78,
          right: 78,
          display: "flex",
          flexDirection: "column",
          gap: 18,
          direction: "rtl",
        }}
      >
        <div
          style={{
            color: "#94A3B8",
            fontSize: 26,
            fontWeight: 600,
            direction: "rtl",
            unicodeBidi: "plaintext",
            textAlign: "right",
          }}
        >
          المصدر: {source}
        </div>

        <div
          style={{
            width: "100%",
            height: 8,
            borderRadius: 999,
            backgroundColor: "rgba(255, 255, 255, 0.12)",
            overflow: "hidden",
          }}
        >
          <div
            style={{
              width: `${progressPct}%`,
              height: "100%",
              borderRadius: 999,
              background: "linear-gradient(90deg, #00E5D1 0%, #E11D48 100%)",
            }}
          />
        </div>
      </div>
    </AbsoluteFill>
  );
};
