# from sqlalchemy import Column, String, Text, ARRAY, ForeignKey, UniqueConstraint, DATE, FLOAT
# from sqlalchemy.dialects.postgresql import INTEGER
# from pgvector.sqlalchemy import Vector
# from app.core.db import Base
# from app.core.config import get_settings


# settings = get_settings()

# class Job(Base):
#     __tablename__ = "jobs"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     job_posting_id = Column(String(255), unique=True, index=True, nullable=False)
#     job_title = Column(Text, nullable=False)
#     job_description = Column(Text)
#     job_requirements = Column(Text)
    
#     # --- THÊM/SỬA CÁC TRƯỜNG SAU ---
#     benefits = Column(Text)                       # TRƯỜNG MỚI
#     experience = Column(String(255))              # TRƯỜNG MỚI
#     job_location = Column(String(255))            # ĐÃ CÓ
#     employment_type = Column(String(100))         # ĐÃ CÓ
#     salary_range = Column(String(255))            # ĐÃ CÓ
#     # --- KẾT THÚC THAY ĐỔI --- 
    

# class JobVector(Base):
#     __tablename__ = "job_vectors"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     job_posting_id = Column(String(255), ForeignKey("jobs.job_posting_id"), unique=True, nullable=False) 
#     job_vector = Column(Vector(settings.MODEL_DIMENSIONS))




# class UserInteraction(Base):
#     __tablename__ = "user_interactions"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     user_id = Column(String(255), nullable=False, index=True)
#     job_posting_id = Column(String(255), ForeignKey("jobs.job_posting_id"), nullable=False, index=True)
#     interaction_type = Column(String(50), default='apply')
    
#     __table_args__ = (
#         UniqueConstraint('user_id', 'job_posting_id', 'interaction_type', name='_user_job_interaction_uc'),
#     )



# # --- PROFILE REPLICA MODELS ---
# #

# class ProfileExperience(Base):
#     __tablename__ = "profile_experiences"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     user_id = Column(String(255), nullable=False, index=True)
#     experience_id = Column(String(255), unique=True, nullable=False)
#     company_name = Column(String(255))
#     position = Column(String(255))
#     description = Column(Text)
#     start_date = Column(DATE)
#     end_date = Column(DATE)

# class ProfileSkill(Base):
#     __tablename__ = "profile_skills"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     user_id = Column(String(255), nullable=False, index=True)
#     skill_id = Column(String(255), unique=True, nullable=False)
#     name = Column(String(255))
#     level = Column(String(100))
#     category = Column(String(100))
#     description = Column(Text)

# class ProfileEducation(Base):
#     __tablename__ = "profile_educations"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     user_id = Column(String(255), nullable=False, index=True)
#     education_id = Column(String(255), unique=True, nullable=False)
#     school_name = Column(String(255))
#     degree = Column(String(255))
#     major = Column(String(255))
#     start_date = Column(DATE)
#     end_date = Column(DATE)
#     grade = Column(FLOAT)
#     description = Column(Text)
    

# class ProfileCertification(Base):
#     __tablename__ = "profile_certifications"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     user_id = Column(String(255), nullable=False, index=True)
#     certification_id = Column(String(255), unique=True, nullable=False)
#     name = Column(String(255))
#     issuer = Column(String(255))
#     description = Column(Text)

# class ProfileProject(Base):
#     __tablename__ = "profile_projects"
    
#     id = Column(INTEGER, primary_key=True, index=True)
#     user_id = Column(String(255), nullable=False, index=True)
#     project_id = Column(String(255), unique=True, nullable=False)
#     name = Column(String(255))
#     description = Column(Text)
#     role = Column(String(255))
#     result = Column(Text)


from sqlalchemy import Column, String, Text, Integer, Float, JSON, TypeDecorator, BINARY
from app.core.db import Base
import uuid

# --- 1. ĐỊNH NGHĨA KIỂU DỮ LIỆU TỰ CHUYỂN ĐỔI (QUAN TRỌNG) ---
class BinaryUUID(TypeDecorator):
    """
    Kiểu dữ liệu này giúp SQLAlchemy:
    - Khi Đọc từ DB: Tự đổi Binary(16) -> String UUID
    - Khi Ghi vào DB: Tự đổi String UUID -> Binary(16)
    """
    impl = BINARY(16)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        # Python -> Database (Ghi)
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value.bytes
        try:
            return uuid.UUID(value).bytes
        except (ValueError, AttributeError):
            return value

    def process_result_value(self, value, dialect):
        # Database -> Python (Đọc)
        if value is None:
            return None
        if isinstance(value, bytes):
            return str(uuid.UUID(bytes=value))
        return value

# --- 2. CÁC MODEL (Dùng BinaryUUID thay cho String(36)) ---

# BẢNG JOB
class Job(Base):
    __tablename__ = "job_posting" 
    
    # SỬA: Dùng BinaryUUID
    id = Column(BinaryUUID, primary_key=True) 
    
    title = Column(String(255))
    description = Column(Text)
    requirements = Column(Text)
    benefits = Column(Text)
    experience = Column(String(255))
    
    min_salary = Column(Float)
    max_salary = Column(Float)

    location_id = Column(BinaryUUID)

    recruiter_id = Column(BinaryUUID)

# BẢNG VECTOR (Bảng này do Python tạo, vẫn dùng String cho dễ nhìn, hoặc BinaryUUID đều được)
# Tuy nhiên, để khớp với Job.id ở trên, nên dùng BinaryUUID
class JobVector(Base):
    __tablename__ = "ai_job_vectors"
    job_id = Column(BinaryUUID, primary_key=True) 
    vector = Column(JSON)

# CÁC BẢNG TƯƠNG TÁC
class JobSeekerLike(Base):
    __tablename__ = "job_seeker_likes"
    job_seeker_id = Column(BinaryUUID, primary_key=True)
    post_id = Column(BinaryUUID, primary_key=True)

class JobSeekerView(Base):
    __tablename__ = "job_seeker_views"
    job_seeker_id = Column(BinaryUUID, primary_key=True)
    post_id = Column(BinaryUUID, primary_key=True)

class Application(Base):
    __tablename__ = "application"
    
    id = Column(String(36), primary_key=True)
    # Trong Java là @JoinColumn(name="resume_id")
    resume_id = Column(String(36)) 
    # Trong Java là @JoinColumn(name="post_id")
    post_id = Column(String(36))
    

# 2. Thêm model Resume (Để truy ra job_seeker_id)
class Resume(Base):
    __tablename__ = "resume" # Tên bảng resume trong MySQL
    
    id = Column(String(36), primary_key=True)
    # Giả sử trong Java Resume có @ManyToOne JobSeeker -> cột là job_seeker_id
    job_seeker_id = Column(String(36))

# CÁC BẢNG HỒ SƠ
class Skill(Base):
    __tablename__ = "skill"
    id = Column(BinaryUUID, primary_key=True)
    job_seeker_id = Column(BinaryUUID)
    name = Column(String(255))

class Experience(Base):
    __tablename__ = "experience"
    id = Column(BinaryUUID, primary_key=True)
    job_seeker_id = Column(BinaryUUID)
    position = Column(String(255))
    description = Column(Text)
    company_name = Column(String(255))

class Project(Base):
    __tablename__ = "project"
    id = Column(BinaryUUID, primary_key=True)
    job_seeker_id = Column(BinaryUUID)
    name = Column(String(255))
    description = Column(Text)
    role = Column(String(255))

class Certification(Base):
    __tablename__ = "certification"
    id = Column(BinaryUUID, primary_key=True)
    job_seeker_id = Column(BinaryUUID)
    name = Column(String(255))
    issuer = Column(String(255))

class Education(Base):
    __tablename__ = "education"
    id = Column(BinaryUUID, primary_key=True)
    job_seeker_id = Column(BinaryUUID)
    school_name = Column(String(255))
    major = Column(String(255))
    degree = Column(String(255))


    # BẢNG HOẠT ĐỘNG (Activity) – mới thêm
class Activity(Base):
    __tablename__ = "activity"

    id = Column(BinaryUUID, primary_key=True)
    job_seeker_id = Column(BinaryUUID)  # FK tới job_seeker.id (Binary(16))

    name = Column(String(255))          # Tên hoạt động
    organization = Column(String(255))  # Tổ chức
    role = Column(String(255))          # Vai trò
    description = Column(Text)          # Mô tả chi tiết


class Recruiter(Base):
    __tablename__ = "recruiter"
    
    # Nếu bạn dùng BinaryUUID thì dùng BinaryUUID, nếu String thì dùng String
    # Dựa trên script MySQL của bạn, ID là BINARY(16), nên dùng BinaryUUID
    id = Column(BinaryUUID, primary_key=True) 
    
    company_name = Column(String(255))
    address = Column(String(255))
    website = Column(String(255))
    phone = Column(String(20))