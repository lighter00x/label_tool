-- 为 source_data 表添加数据锁定相关字段
-- 执行日期: 2025-11-19

ALTER TABLE source_data ADD COLUMN is_locked BOOLEAN DEFAULT FALSE;
ALTER TABLE source_data ADD COLUMN locked_by INT NULL;
ALTER TABLE source_data ADD COLUMN locked_at DATETIME NULL;

-- 添加外键约束（可选，如果需要）
-- ALTER TABLE source_data ADD CONSTRAINT fk_locked_by FOREIGN KEY (locked_by) REFERENCES users(id);

-- 添加索引以提高查询性能
CREATE INDEX idx_is_locked ON source_data(is_locked);
CREATE INDEX idx_locked_by ON source_data(locked_by);
