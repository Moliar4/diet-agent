-- ============================================================
-- AI 营养师 Agent - 云端 MySQL 建表脚本
-- ============================================================
-- 用途：在云端 ECS MySQL 上创建 diet_agent 数据库和全部业务表
-- 使用方法：
--   1. SSH 登录云服务器
--   2. mysql -u root -p < init.sql
--   或在本地连接云端 MySQL 后执行：
--   mysql -h <云端IP> -u root -p < init.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS diet_agent
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE diet_agent;

-- ============================================================
-- 用户表
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(50)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  email         VARCHAR(120) NULL,
  gender        VARCHAR(10)  NULL,
  age           INT          NULL,
  height_cm        FLOAT        NULL,
  weight_kg        FLOAT        NULL,
  target_weight_kg FLOAT        NULL COMMENT '目标体重 kg',
  goal_type       VARCHAR(20)  NULL COMMENT 'lose/maintain/gain_muscle/gain_weight',
  training_intensity VARCHAR(20) NULL COMMENT 'low/medium/high，仅增肌',
  activity_level   VARCHAR(20)  NULL DEFAULT 'light' COMMENT '典型一周活动水平',
  target_date      VARCHAR(10)  NULL COMMENT '目标达成日期 YYYY-MM-DD',
  last_weight_update DATETIME   NULL COMMENT '上次更新体重时间',
  city             VARCHAR(50)  NULL COMMENT '所在城市（天气采集融合用）',
  health_goals     JSON         NULL,
  created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 体检报告表
-- ============================================================
CREATE TABLE IF NOT EXISTS health_reports (
  id                    INT AUTO_INCREMENT PRIMARY KEY,
  user_id               INT          NOT NULL,
  report_name           VARCHAR(100) NOT NULL DEFAULT '体检报告',
  fasting_glucose       FLOAT        NULL COMMENT '空腹血糖 mmol/L',
  postprandial_glucose  FLOAT        NULL COMMENT '餐后血糖 mmol/L',
  total_cholesterol     FLOAT        NULL COMMENT '总胆固醇 mmol/L',
  triglycerides         FLOAT        NULL COMMENT '甘油三酯 mmol/L',
  hdl_cholesterol       FLOAT        NULL COMMENT 'HDL胆固醇 mmol/L',
  ldl_cholesterol       FLOAT        NULL COMMENT 'LDL胆固醇 mmol/L',
  systolic_bp           INT          NULL COMMENT '收缩压 mmHg',
  diastolic_bp          INT          NULL COMMENT '舒张压 mmHg',
  uric_acid             FLOAT        NULL COMMENT '尿酸 μmol/L',
  creatinine            FLOAT        NULL COMMENT '肌酐 μmol/L',
  bun                   FLOAT        NULL COMMENT '尿素氮 mmol/L',
  alt                   FLOAT        NULL COMMENT '谷丙转氨酶 U/L',
  ast                   FLOAT        NULL COMMENT '谷草转氨酶 U/L',
  hemoglobin            FLOAT        NULL COMMENT '血红蛋白 g/L',
  notes                 TEXT         NULL,
  created_at            DATETIME     DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_health_reports_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_health_reports_user (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 口味偏好表
-- ============================================================
CREATE TABLE IF NOT EXISTS taste_preferences (
  id                   INT AUTO_INCREMENT PRIMARY KEY,
  user_id              INT          NOT NULL UNIQUE,
  preferred_flavors    JSON         NULL,
  disliked_foods       JSON         NULL,
  preferred_cuisines   JSON         NULL,
  allergies            JSON         NULL,
  cooking_time_limit   INT          DEFAULT 60,
  difficulty_preference VARCHAR(20) DEFAULT 'medium',
  budget_level         VARCHAR(20) DEFAULT 'medium',
  meal_count           INT          DEFAULT 3,
  knee_injury          BOOLEAN      DEFAULT FALSE,
  updated_at           DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_taste_preferences_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 食谱计划表
-- ============================================================
CREATE TABLE IF NOT EXISTS meal_plans (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  user_id         INT          NOT NULL,
  title           VARCHAR(200) NOT NULL,
  health_summary  JSON         NULL,
  nutrition_goals JSON         NULL,
  plan_data       JSON         NOT NULL,
  shopping_list   JSON         NULL,
  created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_meal_plans_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_meal_plans_user (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 营养知识库表
-- ============================================================
CREATE TABLE IF NOT EXISTS nutrition_knowledge (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  category     VARCHAR(50)  NOT NULL,
  title        VARCHAR(200) NOT NULL,
  content      TEXT         NOT NULL,
  tags         JSON         NULL,
  source       VARCHAR(200) NULL,
  embedding_id VARCHAR(100) NULL,
  created_at   DATETIME     DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_nutrition_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 运动记录表
-- ============================================================
CREATE TABLE IF NOT EXISTS exercise_logs (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  user_id       INT         NOT NULL,
  exercise_id   INT         NOT NULL,
  name          VARCHAR(50) NOT NULL,
  duration      VARCHAR(50) NOT NULL,
  calories_burn INT         DEFAULT 0,
  created_at    DATETIME    DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_exercise_logs_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_exercise_logs_user (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 体重历史表（两周趋势判断）
-- ============================================================
CREATE TABLE IF NOT EXISTS weight_logs (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  user_id     INT          NOT NULL,
  weight_kg   FLOAT        NOT NULL,
  source      VARCHAR(20)  NULL DEFAULT 'manual',
  created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_weight_logs_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_weight_logs_user (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 具象化分量映射表（问题二新增）
-- ============================================================
CREATE TABLE IF NOT EXISTS food_portions (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  food_name    VARCHAR(50)  NOT NULL COMMENT '食物名称',
  visual_unit  VARCHAR(20)  NOT NULL COMMENT '视觉单位（拳头/掌心/捧等）',
  unit_label   VARCHAR(100) NOT NULL COMMENT '完整具象化描述',
  gram_weight  FLOAT        NOT NULL COMMENT '对应克重',
  calories     FLOAT        NOT NULL COMMENT '对应大卡',
  protein      FLOAT        NULL COMMENT '蛋白质g',
  carbs        FLOAT        NULL COMMENT '碳水g',
  fat          FLOAT        NULL COMMENT '脂肪g',
  category     VARCHAR(20)  NOT NULL DEFAULT '其他' COMMENT '分类',
  icon         VARCHAR(20)  NULL COMMENT '前端图标标识',
  created_at   DATETIME     DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_food_portions_name (food_name),
  INDEX idx_food_portions_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 建表完成提示
-- ============================================================
SELECT 'diet_agent 数据库及全部表创建成功！' AS message
UNION ALL
SELECT CONCAT('表数量：', COUNT(*)) FROM information_schema.tables
WHERE table_schema = 'diet_agent';
