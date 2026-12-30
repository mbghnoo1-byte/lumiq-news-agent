import React from 'react';
import {Composition} from 'remotion';
import {NewsVideo,NewsVideoProps} from './NewsVideo';
const layouts=['hook','stat','timeline','comparison','highlight','outro'];
const beats=layouts.map((layout,i)=>({layout,icon:'spark',kicker:'علوم وتقنية',headline:'رحلة الضوء عبر الفضاء',detail:'تجربة علمية بصرية',ttsText:'كيف ينتقل الضوء في الفضاء بهذه السرعة؟',displayText:'كيف ينتقل الضوء في الفضاء بهذه السرعة؟',startFrame:i*90,durationInFrames:90,metric:{numericValue:35,displayText:'35%',suffix:'%',label:'مثال'},items:[{marker:'01',text:'البداية',label:'الأول',value:'60',score:60},{marker:'02',text:'النهاية',label:'الثاني',value:'80',score:80}]}));
const defaults:NewsVideoProps={channelName:'LUMIQ',source:'اختبار',fps:30,durationInFrames:540,beats};
export const RemotionRoot:React.FC=()=> <Composition id="NewsVideo" component={NewsVideo} width={1080} height={1920} fps={30} durationInFrames={540} defaultProps={defaults} calculateMetadata={({props})=>({durationInFrames:props.durationInFrames||540,fps:props.fps||30})}/>;
