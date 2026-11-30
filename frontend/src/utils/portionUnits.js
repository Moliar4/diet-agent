// 把克数换算成“拳头 / 掌心 / 捧 / 碗 / 勺”等视觉单位。
// 后端返回 portion_text / unit_type 时优先使用后端字段，这里只做兜底。

// 一碗米饭的热量，用于把 kcal 折算成「几碗饭」这种直观表达。
// 口径与知识库一致：一拳头大小的米饭 ≈ 150g ≈ 174 kcal（116 kcal/100g）。
export const RICE_BOWL_KCAL = 174
export const RICE_BOWL_GRAMS = 150

export const UNIT_META = {
  fist: { char: '拳', name: '拳头', short: '拳' },
  palm: { char: '掌', name: '掌心', short: '掌' },
  handful: { char: '捧', name: '捧', short: '捧' },
  bunch: { char: '把', name: '把', short: '把' },
  chunk: { char: '块', name: '块', short: '块' },
  root: { char: '根', name: '根', short: '根' },
  bowl: { char: '碗', name: '碗', short: '碗' },
  plate: { char: '盘', name: '盘', short: '盘' },
  count: { char: '只', name: '只', short: '只' },
  cup: { char: '杯', name: '杯', short: '杯' },
  spoon: { char: '勺', name: '勺', short: '勺' }
}

// 关键词按长度从长到短匹配，避免“糙米饭”命中“米饭”后单位错乱。
// 量词规则：捧只给叶菜；菌菇/芦笋/木耳用把；冬瓜南瓜这类块状用块；黄瓜胡萝卜用根。
const RULES = [
  { unit: 'cup', grams: 250, words: ['牛奶', '豆浆', '酸奶', '果汁'] },
  { unit: 'bowl', grams: 300, words: ['小米粥', '山药粥', '粥', '汤'] },
  { unit: 'spoon', grams: 10, words: ['坚果', '烹饪油', '食用油'] },
  {
    unit: 'fist',
    grams: 150,
    words: [
      '米饭', '糙米', '杂粮', '藜麦', '小米', '面条', '荞麦面', '面包', '吐司',
      '燕麦', '紫薯', '玉米', '土豆', '山药', '馒头', '苹果', '香蕉', '水果'
    ]
  },
  { unit: 'fist', grams: 100, words: ['西兰花', '花菜', '菜花'] },
  {
    unit: 'palm',
    grams: 100,
    words: [
      '鸡胸', '鸡腿', '鸡丁', '鸡肉', '牛肉', '牛腩', '猪肉', '里脊', '龙利鱼',
      '三文鱼', '鲈鱼', '鱼', '虾', '豆腐', '肉丸', '丸子', '鸡蛋', '蛋'
    ]
  },
  { unit: 'chunk', grams: 100, words: ['冬瓜', '南瓜', '萝卜', '芋头'] },
  { unit: 'bunch', grams: 100, words: ['菌菇', '香菇', '蘑菇', '木耳', '芦笋', '豆角', '韭菜'] },
  { unit: 'root', grams: 150, words: ['黄瓜', '胡萝卜', '茄子', '丝瓜', '西葫芦'] },
  {
    unit: 'handful',
    grams: 100,
    // 只给叶菜：双手合捧只适合能「捧起来」的东西
    words: ['绿叶菜', '蔬菜', '时蔬', '青菜', '菠菜', '油麦菜', '生菜', '空心菜', '娃娃菜']
  }
]

const SORTED_RULES = RULES.flatMap((rule) =>
  rule.words.map((word) => ({ ...rule, word }))
).sort((a, b) => b.word.length - a.word.length)

function findRule(name) {
  const text = String(name || '')
  return SORTED_RULES.find((rule) => text.includes(rule.word)) || null
}

function phrase(count, unit) {
  const meta = UNIT_META[unit]
  if (!meta) return ''
  if (count === 0.5) return `半${meta.short}`
  if (count === 1) return `一${meta.name}`
  if (count === 1.5) return `一${meta.short}半`
  if (count === 2) return `两${meta.short}`
  if (count === 2.5) return `两${meta.short}半`
  return `三${meta.short}`
}

function roundCount(value) {
  return Math.min(3, Math.max(0.5, Math.round(value * 2) / 2))
}

/**
 * 按食物名 + 克数生成具象描述。
 * @returns {{ text: string, unit: string|null, char: string, grams: number|null }}
 */
export function describePortion(name, grams) {
  const weight = Number(grams) || 0

  if (!weight) {
    return { text: '约 1 份', unit: null, char: '', grams: null }
  }

  // 一个鸡蛋约 50g，直接说“一个鸡蛋”比“半掌心”自然。
  if (weight <= 70 && /鸡蛋|水煮蛋/.test(String(name))) {
    return { text: '约一个鸡蛋', unit: null, char: '', grams: weight }
  }

  const rule = findRule(name)
  if (!rule) {
    return {
      text: weight ? `约 ${Math.round(weight)}g` : '约 1 份',
      unit: null,
      char: '',
      grams: weight || null
    }
  }

  const count = roundCount(weight / rule.grams)
  return {
    text: `约${phrase(count, rule.unit)}`,
    unit: rule.unit,
    char: UNIT_META[rule.unit].char,
    grams: weight || rule.grams
  }
}

/**
 * 按份量系数生成具象描述，用于拍照识别的“份量”交互。
 * @param {number} factor 0.6 / 1.0 / 1.4
 * @param {string} dishName 已识别的菜名，可留空
 */
export function describeFactor(factor, dishName = '') {
  const value = Number(factor) > 0 ? Number(factor) : 1
  const rule = findRule(dishName)

  if (!rule) {
    const generic =
      value <= 0.7 ? '约半份' : value >= 1.3 ? '约一份半' : '约一份'
    return { text: generic, unit: null, char: '', grams: null }
  }

  const count = roundCount(value)
  return {
    text: `约${phrase(count, rule.unit)}`,
    unit: rule.unit,
    char: UNIT_META[rule.unit].char,
    grams: Math.round(rule.grams * value)
  }
}

export function unitMeta(unit) {
  return UNIT_META[unit] || null
}
