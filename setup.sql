-- -- 1. Kích hoạt extension pgvector
-- CREATE EXTENSION IF NOT EXISTS vector;



-- CREATE TABLE IF NOT EXISTS jobs (
--     id SERIAL PRIMARY KEY,
--     job_posting_id VARCHAR(255) UNIQUE NOT NULL, -- Khớp với 'id' (UUID)
--     job_title TEXT NOT NULL,                     -- Khớp với 'title'
--     job_description TEXT,                        -- Khớp với 'description' (Lob)
--     job_requirements TEXT,                       -- Khớp với 'requirements' (Lob)
--     benefits TEXT,                               -- THÊM MỚI (Khớp với 'benefits')
--     experience VARCHAR(255),                     -- THÊM MỚI (Khớp với 'experience')
--     job_location VARCHAR(255),                   -- (Lấy từ 'location.name'?)
--     employment_type VARCHAR(100),                -- Khớp với 'type' (Enum)
--     salary_range VARCHAR(255)                    -- (Bạn có thể tự tạo từ min/maxSalary)
--     -- Các trường khác có thể bỏ qua
-- );

-- -- 3. Bảng lưu vector
-- -- Kích thước 5000 phải khớp với MODEL_DIMENSIONS trong code   5000->88
-- CREATE TABLE IF NOT EXISTS job_vectors (
--     id SERIAL PRIMARY KEY,
--     job_posting_id VARCHAR(255) UNIQUE NOT NULL, -- Đổi tên
--     job_vector vector(88), 
--     FOREIGN KEY (job_posting_id) REFERENCES jobs(job_posting_id) ON DELETE CASCADE
-- );

-- -- 4. Tạo chỉ mục (Index) để tìm kiếm nhanh
-- CREATE INDEX IF NOT EXISTS idx_ivfflat_cosine
-- ON job_vectors
-- USING ivfflat (job_vector vector_cosine_ops)
-- WITH (lists = 100);



-- -- Bảng ghi lại các lượt tương tác (ai ứng tuyển job nào)
-- CREATE TABLE IF NOT EXISTS user_interactions (
--     id SERIAL PRIMARY KEY,
--     user_id VARCHAR(255) NOT NULL,
--     job_posting_id VARCHAR(255) NOT NULL,
--     -- 'apply' (ứng tuyển) là tín hiệu mạnh nhất.
--     -- 'view' (xem) hoặc 'save' (lưu) là tín hiệu yếu hơn.
--     interaction_type VARCHAR(50) DEFAULT 'apply',
--     created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
--     -- Đảm bảo một người không ứng tuyển 1 job nhiều lần
--     UNIQUE (user_id, job_posting_id, interaction_type)
-- );

-- -- Tạo index để tăng tốc truy vấn
-- CREATE INDEX IF NOT EXISTS idx_user_interactions_user ON user_interactions (user_id);
-- CREATE INDEX IF NOT EXISTS idx_user_interactions_job ON user_interactions (job_posting_id);


    


-- -- -----------------new -------------------

-- -- ----------------------------------------------------
-- -- PHẦN 3: BẢNG SAO CHÉP HỒ SƠ (PROFILE REPLICA TABLES)
-- -- ----------------------------------------------------

-- -- Phản chiếu Entity "WorkExperience"
-- CREATE TABLE IF NOT EXISTS profile_experiences (
--     id SERIAL PRIMARY KEY,
--     user_id VARCHAR(255) NOT NULL,              -- Đây là 'job_seeker_id' (UUID) từ Spring
--     experience_id VARCHAR(255) UNIQUE NOT NULL, -- Đây là 'id' (UUID) của WorkExperience
--     company_name VARCHAR(255),
--     position VARCHAR(255),                      -- Khớp với 'position' trong Entity
--     description TEXT,
--     start_date DATE,
--     end_date DATE
-- );
-- -- Tạo index để tìm kiếm theo user_id
-- CREATE INDEX IF NOT EXISTS idx_profile_experiences_user ON profile_experiences (user_id);


-- -- Phản chiếu Entity "Skill"
-- CREATE TABLE IF NOT EXISTS profile_skills (
--     id SERIAL PRIMARY KEY,
--     user_id VARCHAR(255) NOT NULL,
--     skill_id VARCHAR(255) UNIQUE NOT NULL, -- ID (UUID) của Skill
--     name VARCHAR(255),
--     level VARCHAR(100),                   -- Enum 'SkillLevel' (lưu dưới dạng string)
--     category VARCHAR(100),                -- Enum 'SkillType' (lưu dưới dạng string)
--     description TEXT
-- );
-- CREATE INDEX IF NOT EXISTS idx_profile_skills_user ON profile_skills (user_id);


-- -- Phản chiếu Entity "Education"
-- CREATE TABLE IF NOT EXISTS profile_educations (
--     id SERIAL PRIMARY KEY,
--     user_id VARCHAR(255) NOT NULL,
--     education_id VARCHAR(255) UNIQUE NOT NULL, -- ID (UUID) của Education
--     school_name VARCHAR(255),
--     degree VARCHAR(255),
--     major VARCHAR(255),
--     grade FLOAT,
--     description TEXT,
--     start_date DATE,
--     end_date DATE
-- );
-- CREATE INDEX IF NOT EXISTS idx_profile_educations_user ON profile_educations (user_id);


-- -- Phản chiếu Entity "Certification"
-- CREATE TABLE IF NOT EXISTS profile_certifications (
--     id SERIAL PRIMARY KEY,
--     user_id VARCHAR(255) NOT NULL,
--     certification_id VARCHAR(255) UNIQUE NOT NULL, -- ID (UUID) của Certification
--     name VARCHAR(255),
--     issuer VARCHAR(255),
--     description TEXT
--     -- Chúng ta tạm bỏ qua các trường URL/credential, chỉ lấy văn bản
-- );
-- CREATE INDEX IF NOT EXISTS idx_profile_certifications_user ON profile_certifications (user_id);


-- -- Phản chiếu Entity "Project"
-- CREATE TABLE IF NOT EXISTS profile_projects (
--     id SERIAL PRIMARY KEY,
--     user_id VARCHAR(255) NOT NULL,
--     project_id VARCHAR(255) UNIQUE NOT NULL, -- ID (UUID) của Project
--     name VARCHAR(255),
--     description TEXT,
--     role VARCHAR(255),
--     result TEXT
--     -- bỏ qua 'Link' vì nó là một quan hệ phức tạp
-- );
-- CREATE INDEX IF NOT EXISTS idx_profile_projects_user ON profile_projects (user_id);



-- -- /////////////   tạo ảo interact

-- -- 1. Xóa sạch dữ liệu cũ (Khuyên dùng để dữ liệu sạch sẽ)
-- TRUNCATE TABLE user_interactions RESTART IDENTITY;

-- -- 2. Chèn dữ liệu (Đã thêm xử lý chống lỗi trùng lặp)
-- INSERT INTO user_interactions (user_id, job_posting_id, interaction_type)
-- SELECT 
--     u.user_id,
--     j.job_posting_id,
--     -- Random loại tương tác theo trọng số
--     (ARRAY['apply', 'save', 'save', 'view', 'view', 'view', 'view', 'view', 'view', 'view'])[floor(random() * 10 + 1)] as interaction_type
-- FROM 
--     -- A. Danh sách User của bạn
--     (VALUES 
--         -- 👇 DÁN DANH SÁCH USER_ID CỦA BẠN VÀO ĐÂY 👇
--          ('32363300-0000-0000-0000-000000000000'),
--     ('32363900-0000-0000-0000-000000000000'),
--     ('32333300-0000-0000-0000-000000000000'),
--     ('31333100-0000-0000-0000-000000000000'),
--     ('31363900-0000-0000-0000-000000000000')
  
--         -- ... (Nhớ dán hết list user và KHÔNG có dấu phẩy ở dòng cuối cùng) ...
--     ) AS u(user_id)
-- CROSS JOIN 
--     -- B. Lấy TOÀN BỘ Job
--     jobs j 
-- -- C. Xáo trộn ngẫu nhiên
-- ORDER BY random()
-- -- D. Giới hạn số lượng (Tăng lên 3000 để dữ liệu dày hơn)
-- LIMIT 3000
-- -- E. QUAN TRỌNG: Bỏ qua nếu trùng lặp (Fix lỗi SQL state: 23505)
-- ON CONFLICT (user_id, job_posting_id, interaction_type) DO NOTHING;

-- -- 3. Kiểm tra kết quả
-- SELECT 
--     count(*) as total_interactions, 
--     count(DISTINCT job_posting_id) as unique_jobs_interacted 
-- FROM user_interactions;



-- MYSQL

CREATE TABLE IF NOT EXISTS ai_job_vectors (
    job_id VARCHAR(36) PRIMARY KEY,
    vector JSON
);