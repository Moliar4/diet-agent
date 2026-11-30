// 运动教学视频配置
//
// 来源与合规说明：
// - B 站视频走官方 iframe 嵌入播放器（player.bilibili.com），不做下载搬运
// - 开合跳用 Pexels 免费可商用示范视频（自托管于 /videos/exercises/）
// - 训练方法体系参考：浙江大学中国大学 MOOC《体能》
//   （https://www.icourse163.org/learn/ZJU-1463177163），课件页仅作跳转引用
const MOOC_BASE =
  'https://www.icourse163.org/learn/ZJU-1463177163?tid=1469321443#/learn/content?type=detail&id='

function mooc(id) {
  return `${MOOC_BASE}${id}&sm=1`
}

export const MOOC_COURSE_URL =
  'https://www.icourse163.org/learn/ZJU-1463177163?tid=1469321443'

// 按运动名匹配（与后端 exercise_presets.py 的 name 字段一致）
export const EXERCISE_VIDEOS = {
  慢跑: {
    type: 'bilibili',
    bvid: 'BV1kyyLYPEm2',
    title: '正确跑姿教学（奥运竞走冠军 王丽萍）',
    moocUrl: mooc(1252140014),
    moocLabel: '跑步运动 · 第 3 章',
  },
  开合跳: {
    type: 'file',
    src: '/videos/exercises/jumping-jacks.mp4',
    title: '开合跳标准示范',
    moocUrl: mooc(1252140017),
    moocLabel: '跳跃运动 · 第 4 章',
  },
  快走: {
    type: 'bilibili',
    bvid: 'BV16u411S7ZA',
    title: '健步走正确姿势教学',
    moocUrl: mooc(1252140009),
    moocLabel: '走步运动 · 第 2 章',
  },
  游泳: {
    type: 'bilibili',
    aid: 16404880,
    title: '自由泳入门系统教学（梦觉教练）',
    moocUrl: MOOC_COURSE_URL,
    moocLabel: '《体能》课程主页',
  },
  上肢训练: {
    type: 'bilibili',
    bvid: 'BV1Fp4y1d73D',
    title: '哑铃上肢动作教学（卓叔）',
    moocUrl: mooc(1252140037),
    moocLabel: '上肢力量训练 · 8.1',
  },
  拉伸运动: {
    type: 'bilibili',
    bvid: 'BV169bQzuEHS',
    title: '运动后拉伸跟练（10 分钟）',
    moocUrl: mooc(1252140043),
    moocLabel: '拉伸运动 · 第 9 章',
  },
}

export function getExerciseVideo(name) {
  return EXERCISE_VIDEOS[name] || null
}

export function bilibiliSrc(video) {
  const id = video.bvid ? `bvid=${video.bvid}` : `aid=${video.aid}`
  return `https://player.bilibili.com/player.html?${id}&page=1&autoplay=0&high_quality=1`
}
