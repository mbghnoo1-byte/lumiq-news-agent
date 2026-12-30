import React from "react";
import { Composition } from "remotion";
import { NewsVideo, NewsVideoProps } from "./NewsVideo";

const defaultProps: NewsVideoProps = {
  channelName: "LUMIQ",
  badge: "علوم وتقنية",
  hook: "اكتشاف علمي جديد يغيّر مستقبل الذكاء الاصطناعي",
  scenes: [
    {
      tag: "01",
      title: "نموذج متطور",
      body: "تطوير نظام حاسوبي جديد يحلل البيانات المعقدة بسرعة فائقة.",
    },
    {
      tag: "02",
      title: "دقة عالية",
      body: "يحقق النموذج نتائج دقيقة تساعد الباحثين في تسريع التجارب.",
    },
    {
      tag: "03",
      title: "تأثير مستقبلي",
      body: "يفتح هذا الابتكار آفاقاً واسعة في الطب والتكنولوجيا الحديثة.",
    },
  ],
  source: "أخبار العلوم",
  fps: 30,
  durationInFrames: 360,
  hookFrames: 90,
  sceneDurations: [90, 90, 90],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="NewsVideo"
      component={NewsVideo}
      durationInFrames={defaultProps.durationInFrames}
      fps={defaultProps.fps}
      width={1080}
      height={1920}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => {
        return {
          durationInFrames: props.durationInFrames || 360,
          fps: props.fps || 30,
        };
      }}
    />
  );
};
