from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from typing import List, Dict, Any
import joblib
from sqlalchemy.orm import Session
import os
import implicit
from scipy.sparse import csr_matrix
import pandas as pd
from sqlalchemy.sql import text
import uuid
from datetime import datetime

from app.core.config import Settings
from app.db.models import (
    Job,
    JobVector,
    Recruiter,
    Skill,
    Experience,
    Education,
    Certification,
    Project,
    JobSeekerLike,
    JobSeekerView,
    Application,
)

# Các model tuỳ chọn – có thì dùng, không có thì bỏ qua
try:
    from app.db.models import JobSeeker  # type: ignore

    HAS_JOB_SEEKER_MODEL = True
except Exception:
    JobSeeker = None  # type: ignore
    HAS_JOB_SEEKER_MODEL = False

try:
    from app.db.models import Activity  # type: ignore

    HAS_ACTIVITY_MODEL = True
except Exception:
    Activity = None  # type: ignore
    HAS_ACTIVITY_MODEL = False

from app.schemas.job import JobPostIngest
from app.schemas.recommendation import CompanyRecommendation, Recommendation
from app.schemas.candidate import CandidateProfile


class RecommendationEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        # Kích thước vector của all-MiniLM-L6-v2
        self.MODEL_DIMENSIONS = 384

        # --- 1. Content-Based (SBERT) ---
        print("[Engine] Đang tải model ngôn ngữ SBERT (lần đầu có thể hơi lâu)...")
        self.sbert_model = SentenceTransformer("all-MiniLM-L6-v2")
        print("[Engine] SBERT đã sẵn sàng!")

        # --- 2. Collaborative Filtering (CF) & Metadata ---
        self.cf_model_path = "model_artifacts/cf_als_model.joblib"
        self.cf_model = None
        self.user_map_reverse: Dict[str, int] = {}
        self.job_map_reverse: Dict[str, int] = {}
        self.job_map_forward: Dict[int, str] = {}

        # Metadata (RAM) – dùng cho time-decay & lọc job hết hạn
        # job_metadata[job_id] = {"created_at": datetime, "expired_at": datetime|None}
        self.job_metadata: Dict[str, Dict[str, Any]] = {}
        # Độ phổ biến (0–1) dựa trên view/save/apply
        self.popularity_map: Dict[str, float] = {}

        self.load_cf_model()

    # =====================================================================
    # 0. HELPER: CHUYỂN UUID/BINARY -> STRING
    # =====================================================================

    def _to_str(self, value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value
        if isinstance(value, uuid.UUID):
            return str(value)
        if isinstance(value, bytes):
            try:
                return str(uuid.UUID(bytes=value))
            except Exception:
                # fallback: hex
                return value.hex()
        return str(value)

    # =====================================================================
    # 1. PREPROCESSING TEXT
    # =====================================================================

    def _preprocess_job(
        self,
        job: JobPostIngest,
        *,
        min_salary: float | int | None = None,
        max_salary: float | int | None = None,
    ) -> str:
        """
        Ghép các thuộc tính job thành đoạn text có ngữ cảnh cho SBERT.
        Lương được truyền qua tham số riêng, không đụng schema Pydantic.
        """
        title = (job.job_title or "").strip()
        desc = (job.job_description or "").strip()
        reqs = (job.job_requirements or "").strip()
        exp = (job.experience or "").strip()
        ben = (job.benefits or "").strip()
        loc = (job.job_location or "").strip()
        emp = (job.employment_type or "").strip()

        salary_text = ""
        if min_salary is not None or max_salary is not None:
            salary_text = f"Mức lương từ {min_salary or ''} đến {max_salary or ''}. "

        text = (
            f"Tiêu đề công việc: {title}. "
            f"Loại hình: {emp}. "
            f"Địa điểm làm việc: {loc}. "
            f"{salary_text}"
            f"Yêu cầu: {reqs}. "
            f"Kinh nghiệm: {exp}. "
            f"Quyền lợi: {ben}. "
            f"Mô tả chi tiết: {desc}."
        )

        return text.lower().strip()

    def _preprocess_candidate(self, profile: CandidateProfile) -> str:
        """
        Ghép CandidateProfile thành text – tránh 'None', thêm location.
        """
        skills_txt = ", ".join(profile.skill) if profile.skill else ""
        career_txt = profile.career_objective or ""
        work_txt = profile.work or ""
        cert_txt = profile.certificate or ""
        edu_txt = profile.experience or ""
        loc_txt = profile.location or ""

        text = (
            f"Kỹ năng chuyên môn: {skills_txt}. "
            f"Địa điểm mong muốn: {loc_txt}. "
            f"Mục tiêu nghề nghiệp: {career_txt}. "
            f"Kinh nghiệm làm việc: {work_txt}. "
            f"Chứng chỉ: {cert_txt}. "
            f"Học vấn: {edu_txt}."
        )
        return text.lower().strip()

    # giữ cho tương thích code cũ
    def load_vectorizer(self):
        return None

    def save_vectorizer(self):
        pass

    # =====================================================================
    # 2. TRAIN CONTENT-BASED (SBERT -> MySQL)
    # =====================================================================

    def train(self, db: Session) -> Dict[str, Any]:
        print("[Engine] Bắt đầu tạo vector ngữ nghĩa (SBERT) từ MySQL...")

        all_jobs: List[Job] = db.query(Job).all()
        if not all_jobs:
            return {"status": "no_jobs", "total_jobs": 0}

        documents: List[str] = []
        job_ids: List[str] = []
        self.job_metadata = {}  # reset metadata

        for j in all_jobs:
            str_id = self._to_str(j.id)
            if not str_id:
                continue

            # created_at & expired_at
            created_at = getattr(j, "created_at", None) or datetime.now()
            # Java side có expiredAt, Python side thường expired_at
            if hasattr(j, "expiredAt"):
                expired_at = getattr(j, "expiredAt", None)
            else:
                expired_at = getattr(j, "expired_at", None)

            self.job_metadata[str_id] = {
                "created_at": created_at,
                "expired_at": expired_at,
            }

            # location
            location_name = ""
            if getattr(j, "location", None) is not None and getattr(
                j.location, "name", None
            ):
                location_name = j.location.name

            # type (JobType enum)
            employment_type = ""
            if getattr(j, "type", None) is not None:
                employment_type = str(j.type)

            # salary – tên field phụ thuộc models của bạn
            # thử cả min_salary/max_salary và minSalary/maxSalary
            min_salary = getattr(j, "min_salary", None)
            if min_salary is None and hasattr(j, "minSalary"):
                min_salary = getattr(j, "minSalary")

            max_salary = getattr(j, "max_salary", None)
            if max_salary is None and hasattr(j, "maxSalary"):
                max_salary = getattr(j, "maxSalary")

            temp_job = JobPostIngest(
                job_posting_id=str_id,
                job_title=j.title or "",
                job_description=j.description or "",
                job_requirements=j.requirements or "",
                benefits=j.benefits or "",
                experience=j.experience or "",
                job_location=location_name,
                employment_type=employment_type,
            )

            doc_text = self._preprocess_job(
                temp_job,
                min_salary=min_salary,
                max_salary=max_salary,
            )
            documents.append(doc_text)
            job_ids.append(str_id)

        try:
            print(f"[Engine] Đang mã hoá {len(documents)} công việc bằng SBERT...")
            embeddings = self.sbert_model.encode(documents, show_progress_bar=True)

            # Xoá vector cũ
            db.query(JobVector).delete()

            vector_objects: List[JobVector] = []
            for i, jid in enumerate(job_ids):
                vec_list = embeddings[i].tolist()
                vector_objects.append(JobVector(job_id=jid, vector=vec_list))

            db.bulk_save_objects(vector_objects)
            db.commit()

            os.makedirs("model_artifacts", exist_ok=True)
            joblib.dump(self.job_metadata, "model_artifacts/job_metadata.joblib")

            print(f"[Engine] Huấn luyện Content-Based xong! Tổng jobs: {len(job_ids)}")
            return {"status": "trained_success", "total_jobs": len(job_ids)}
        except Exception as e:
            print(f"[Engine] Lỗi train CB: {e}")
            db.rollback()
            return {"status": "error", "message": str(e)}

    # =====================================================================
    # 3. LOAD & TRAIN CF
    # =====================================================================

    def load_cf_model(self) -> None:
        try:
            if os.path.exists(self.cf_model_path):
                artifacts = joblib.load(self.cf_model_path)
                self.cf_model = artifacts.get("model")
                self.user_map_reverse = artifacts.get("user_map_reverse", {})
                self.job_map_reverse = artifacts.get("job_map_reverse", {})
                self.job_map_forward = artifacts.get("job_map_forward", {})
                self.popularity_map = artifacts.get("popularity_map", {})
                print("[Engine] Đã tải mô hình CF & Popularity.")

            if os.path.exists("model_artifacts/job_metadata.joblib"):
                self.job_metadata = joblib.load("model_artifacts/job_metadata.joblib")
                print("[Engine] Đã tải Job Metadata (Time Decay & Expired).")
        except Exception as e:
            print(f"[Engine] Lỗi tải model: {e}")

    def train_collaborative_filtering(self, db: Session) -> Dict[str, Any]:
        print("[Engine] Bắt đầu huấn luyện CF (ALS) từ MySQL...")

        # 1. Lấy dữ liệu từ likes/views/applications
        df_likes = pd.read_sql(db.query(JobSeekerLike).statement, db.bind)
        df_likes["interaction_type"] = "save"

        df_views = pd.read_sql(db.query(JobSeekerView).statement, db.bind)
        df_views["interaction_type"] = "view"

        sql_app = """
            SELECT r.job_seeker_id AS job_seeker_id, a.post_id AS post_id
            FROM application a 
            JOIN resume r ON a.resume_id = r.id
        """
        df_apps = pd.read_sql(text(sql_app), db.bind)
        df_apps["interaction_type"] = "apply"

        data = pd.concat([df_likes, df_views, df_apps], ignore_index=True)
        data.rename(
            columns={"job_seeker_id": "user_id", "post_id": "job_posting_id"},
            inplace=True,
        )

        if data.empty:
            return {"status": "no_interactions"}

        # 2. Chuẩn hoá UUID
        if "user_id" in data.columns:
            data["user_id"] = data["user_id"].apply(self._to_str)
        if "job_posting_id" in data.columns:
            data["job_posting_id"] = data["job_posting_id"].apply(self._to_str)

        data = data.dropna(subset=["user_id", "job_posting_id"])

        # 3. Popularity
        pop_counts = data["job_posting_id"].value_counts()
        max_pop = pop_counts.max()
        if max_pop > 0:
            self.popularity_map = (pop_counts / max_pop).to_dict()
        else:
            self.popularity_map = {}

        # 4. Confidence cho ALS
        interaction_weights = {"apply": 10.0, "save": 5.0, "view": 1.0}
        data["confidence"] = data["interaction_type"].map(interaction_weights).fillna(
            0.1
        )

        grouped_data = (
            data.groupby(["user_id", "job_posting_id"])["confidence"].sum().reset_index()
        )

        user_cat = grouped_data["user_id"].astype("category")
        job_cat = grouped_data["job_posting_id"].astype("category")
        grouped_data["user_idx"] = user_cat.cat.codes
        grouped_data["job_idx"] = job_cat.cat.codes

        self.user_map_reverse = {
            u: i for i, u in enumerate(user_cat.cat.categories)
        }
        self.job_map_reverse = {
            j: i for i, j in enumerate(job_cat.cat.categories)
        }
        self.job_map_forward = {v: k for k, v in self.job_map_reverse.items()}

        sparse_matrix = csr_matrix(
            (grouped_data["confidence"], (grouped_data["user_idx"], grouped_data["job_idx"])),
            shape=(len(self.user_map_reverse), len(self.job_map_reverse)),
        )

        model = implicit.als.AlternatingLeastSquares(
            factors=64, regularization=0.01, iterations=30
        )
        model.fit(sparse_matrix.T)  # item-user matrix
        self.cf_model = model

        os.makedirs("model_artifacts", exist_ok=True)
        joblib.dump(
            {
                "model": self.cf_model,
                "user_map_reverse": self.user_map_reverse,
                "job_map_reverse": self.job_map_reverse,
                "job_map_forward": self.job_map_forward,
                "popularity_map": self.popularity_map,
            },
            self.cf_model_path,
        )

        print(
            f"[Engine] Huấn luyện CF xong. Users: {len(self.user_map_reverse)}, Jobs: {len(self.job_map_reverse)}"
        )
        return {
            "status": "cf_trained_success",
            "users": len(self.user_map_reverse),
            "jobs": len(self.job_map_reverse),
        }

    # =====================================================================
    # 4. BUILD PROFILE ỨNG VIÊN
    # =====================================================================

    def _build_profile_from_db(self, db: Session, user_id: str) -> CandidateProfile:
        seeker = None
        if HAS_JOB_SEEKER_MODEL:
            try:
                seeker = db.query(JobSeeker).filter(JobSeeker.id == user_id).first()
            except Exception:
                seeker = None

        skills = db.query(Skill).filter(Skill.job_seeker_id == user_id).all()
        exps = db.query(Experience).filter(Experience.job_seeker_id == user_id).all()
        projs = db.query(Project).filter(Project.job_seeker_id == user_id).all()
        certs = db.query(Certification).filter(
            Certification.job_seeker_id == user_id
        ).all()
        edus = db.query(Education).filter(Education.job_seeker_id == user_id).all()

        acts = []
        if HAS_ACTIVITY_MODEL:
            try:
                acts = db.query(Activity).filter(
                    Activity.job_seeker_id == user_id
                ).all()
            except Exception:
                acts = []

        skill_list = [s.name for s in skills if s.name]

        work_text = " ".join(
            [
                f"{e.position or ''} {e.description or ''} {e.company_name or ''}"
                for e in exps
                if e.position
            ]
        )

        project_text = " ".join(
            [
                f"{p.name or ''} {p.description or ''} {p.role or ''}"
                for p in projs
                if p.name
            ]
        )

        activity_text = ""
        if acts:
            activity_text = " ".join(
                [
                    f"{a.name or ''} {a.role or ''} {a.organization or ''}"
                    for a in acts
                    if a.name
                ]
            )

        cert_text = " ".join(
            [f"{c.name or ''} {c.issuer or ''}" for c in certs if c.name]
        )

        edu_text = " ".join(
            [
                f"{ed.degree or ''} {ed.major or ''} {ed.school_name or ''}"
                for ed in edus
                if ed.degree or ed.major or ed.school_name
            ]
        )

        location = None
        if seeker is not None and getattr(seeker, "address", None):
            location = seeker.address

        print(f"--- [DEBUG PROFILE] User: {user_id} ---")
        print(f"Skills: {skill_list}")
        print(f"Location: {location}")

        return CandidateProfile(
            user_id=user_id,
            skill=skill_list,
            work=" ".join([work_text, project_text, activity_text]).strip(),
            certificate=cert_text.strip(),
            experience=edu_text.strip(),
            location=location,
            career_objective=None,
        )

    # =====================================================================
    # 5. CONTENT-BASED + TIME DECAY + FILTER HẾT HẠN
    # =====================================================================

    @staticmethod
    def _sigmoid(x: float) -> float:
        return float(1 / (1 + np.exp(-x)))

    def _job_is_expired(self, job_id: str, now: datetime | None = None) -> bool:
        if now is None:
            now = datetime.now()

        meta = self.job_metadata.get(job_id)
        if not meta:
            return False

        expired_at = meta.get("expired_at") or meta.get("deadline")
        if expired_at is None:
            return False

        if isinstance(expired_at, str):
            try:
                expired_at = datetime.fromisoformat(expired_at)
            except Exception:
                return False

        try:
            return expired_at < now
        except Exception:
            return False

    def _get_content_based_candidates(
        self, db: Session, profile: CandidateProfile, exclude_ids: List[str], limit: int
    ) -> List[Recommendation]:
        query_text = self._preprocess_candidate(profile)
        if not query_text.strip():
            return []

        try:
            query_vec = self.sbert_model.encode([query_text])

            all_vectors: List[JobVector] = db.query(JobVector).all()
            if not all_vectors:
                return []

            valid_vectors: List[List[float]] = []
            valid_ids: List[str] = []

            for jv in all_vectors:
                str_job_id = self._to_str(jv.job_id)
                if not str_job_id:
                    continue
                if str_job_id in exclude_ids:
                    continue
                if self._job_is_expired(str_job_id):
                    continue
                valid_vectors.append(jv.vector)
                valid_ids.append(str_job_id)

            if not valid_vectors:
                return []

            job_matrix = np.array(valid_vectors)
            scores = cosine_similarity(query_vec, job_matrix)[0]

            now = datetime.now()
            final_candidates: List[tuple[str, float]] = []

            for idx, score in enumerate(scores):
                if score < 0.1:
                    continue

                jid = valid_ids[idx]
                meta = self.job_metadata.get(jid, {})
                job_created = meta.get("created_at") or meta.get("date") or now

                if isinstance(job_created, str):
                    try:
                        job_created = datetime.fromisoformat(job_created)
                    except Exception:
                        job_created = now

                days_old = max((now - job_created).days, 0)

                decay = 1.0
                if days_old > 30:
                    decay = 0.9
                if days_old > 90:
                    decay = 0.8

                final_score = float(score) * decay
                final_candidates.append((jid, final_score))

            final_candidates.sort(key=lambda x: x[1], reverse=True)
            return [
                Recommendation(job_id=jid, score=s)
                for jid, s in final_candidates[: limit * 2]
            ]
        except Exception as e:
            print(f"[Engine] CB Error: {e}")
            return []

    # =====================================================================
    # 6. HÀM GỢI Ý CUỐI CÙNG
    # =====================================================================

    def get_recommendations(
        self, db: Session, user_id: str, exclude_ids: List[str], limit: int
    ) -> List[Recommendation]:
        # 1. Build profile
        try:
            profile = self._build_profile_from_db(db, user_id)
        except Exception as e:
            print(f"[Engine] Build profile error, dùng profile rỗng. Lỗi: {e}")
            profile = CandidateProfile(
                user_id=user_id,
                skill=[],
                work="",
                certificate="",
                experience="",
                location=None,
                career_objective=None,
            )

        # 2. Content-based
        cb_results = self._get_content_based_candidates(
            db, profile, exclude_ids, limit=100
        )

        # 3. Dynamic weighting
        w_cb, w_cf, w_pop = 1.0, 0.0, 0.0
        user_idx = self.user_map_reverse.get(user_id)
        is_cf_ready = self.cf_model is not None and user_idx is not None

        if is_cf_ready:
            w_cb, w_cf, w_pop = 0.3, 0.5, 0.2

        # 4. CF scores
        cf_score_map: Dict[str, float] = {}
        if is_cf_ready:
            try:
                cf_ids, cf_scores = self.cf_model.recommend(
                    userid=user_idx,
                    user_items=None,
                    N=100,
                    filter_already_liked_items=False,
                )
                for i, job_idx in enumerate(cf_ids):
                    raw_jid = self.job_map_forward.get(job_idx)
                    jid = self._to_str(raw_jid)
                    if not jid:
                        continue
                    cf_score_map[jid] = self._sigmoid(cf_scores[i])
            except Exception as e:
                print(f"[Engine] CF Error: {e}")

        now = datetime.now()

        # 5. Fallback nếu CB rỗng nhưng CF có
        if not cb_results and is_cf_ready:
            print("[Engine] CB rỗng. Dùng thuần CF (đã lọc job hết hạn)...")
            results: List[Recommendation] = []
            for jid, score in cf_score_map.items():
                if jid in exclude_ids:
                    continue
                if self._job_is_expired(jid, now):
                    continue
                results.append(Recommendation(job_id=jid, score=score))
            results.sort(key=lambda x: x.score, reverse=True)
            return results[:limit]

        # 6. Merge scores
        final_map: Dict[str, float] = {}

        # 6.1 CB
        for res in cb_results:
            if self._job_is_expired(res.job_id, now):
                continue
            final_map[res.job_id] = res.score * w_cb

        # 6.2 CF
        for jid, score in cf_score_map.items():
            if jid in exclude_ids:
                continue
            if self._job_is_expired(jid, now):
                continue
            if jid in final_map:
                final_map[jid] += score * w_cf
            elif is_cf_ready:
                final_map[jid] = score * w_cf

        # 6.3 Popularity
        for jid in list(final_map.keys()):
            pop_score = self.popularity_map.get(jid, 0.0)
            final_map[jid] += pop_score * w_pop

        # 7. Sort & final
        final_results = [
            Recommendation(job_id=self._to_str(k), score=float(v))
            for k, v in final_map.items()
            if not self._job_is_expired(k, now)
        ]
        final_results.sort(key=lambda x: x.score, reverse=True)

        # 8. Fallback cuối: top popular
        if not final_results:
            print("[Engine] Rỗng toàn tập. Trả về Top Popular Jobs (đã lọc hết hạn).")
            sorted_pop = sorted(
                self.popularity_map.items(), key=lambda x: x[1], reverse=True
            )
            recs: List[Recommendation] = []
            for jid, score in sorted_pop:
                if len(recs) >= limit:
                    break
                if self._job_is_expired(jid, now):
                    continue
                if jid in exclude_ids:
                    continue
                recs.append(
                    Recommendation(job_id=self._to_str(jid), score=float(score))
                )
            return recs

        return final_results[:limit]

    # =====================================================================
    # 7. GỢI Ý DOANH NGHIỆP (COMPANY MATCHING)
    # =====================================================================
    
    def get_company_recommendations(
        self, db: Session, user_id: str, limit: int = 10
    ) -> List[CompanyRecommendation]:
        
        # 1. Lấy danh sách Job gợi ý (Lấy số lượng lớn để gom nhóm, ví dụ 50 job)
        # Dùng lại hàm get_recommendations có sẵn
        job_recs = self.get_recommendations(
            db, user_id, exclude_ids=[], limit=50 
        )
        
        if not job_recs:
            return []

        # 2. Lấy danh sách Job ID từ kết quả gợi ý
        recommended_job_ids = [rec.job_id for rec in job_recs]
        
        # Map: job_id -> score (để tí nữa cộng điểm)
        job_score_map = {rec.job_id: rec.score for rec in job_recs}

        # 3. Query DB để lấy thông tin Recruiter (Company) của các job này
        # Cần JOIN bảng Job và Recruiter
        # Lưu ý xử lý ID: cần convert string ID sang Binary để query nếu dùng BinaryUUID
        
        # Chuyển list string ID sang list ID khớp DB (Binary hoặc String tùy model)
        # Ở đây giả sử SQL Alchemy tự handle việc convert trong filter in_
        # Tuy nhiên với BinaryUUID custom type, ta nên truyền string uuid, nó tự process.
        
        results = (
            db.query(Job.id, Recruiter.id, Recruiter.company_name, Recruiter.address, Recruiter.website)
            .join(Recruiter, Job.recruiter_id == Recruiter.id)
            .filter(Job.id.in_(recommended_job_ids))
            .all()
        )

        # 4. Gom nhóm và Tính điểm (Aggregation)
        company_stats = {} 
        # Cấu trúc: { rec_id: { 'score': float, 'count': int, 'info': obj } }

        for row in results:
            # row: (job_id, rec_id, name, address, website)
            jid_str = self._to_str(row[0])
            rec_id_str = self._to_str(row[1])
            
            if rec_id_str not in company_stats:
                company_stats[rec_id_str] = {
                    "score": 0.0,
                    "count": 0,
                    "name": row[2],
                    "address": row[3],
                    "website": row[4]
                }
            
            # Lấy điểm của job đó cộng vào điểm công ty
            job_score = job_score_map.get(jid_str, 0.0)
            
            # Chiến thuật cộng điểm:
            # Tổng điểm (Sum): Ưu tiên công ty có NHIỀU job hợp.
            # Trung bình (Avg): Ưu tiên công ty có job hợp "chất lượng" (dù ít).
            # Ở đây dùng SUM để suggest môi trường làm việc (nhiều cơ hội).
            company_stats[rec_id_str]["score"] += job_score
            company_stats[rec_id_str]["count"] += 1

        # 5. Convert sang List và Sắp xếp
        final_list = []
        for cid, data in company_stats.items():
            final_list.append(CompanyRecommendation(
                company_id=cid,
                company_name=data["name"] or "Unknown Company",
                address=data["address"],
                website=data["website"],
                score=data["score"], # Tổng điểm
                match_job_count=data["count"]
            ))
            
        # Sắp xếp giảm dần theo Score
        final_list.sort(key=lambda x: x.score, reverse=True)
        
        return final_list[:limit]
    
    # =====================================================================
    # 8. TÌM VIỆC LÀM TƯƠNG TỰ (ITEM-TO-ITEM)
    # =====================================================================

    def get_similar_jobs(
        self, db: Session, job_id: str, limit: int = 6
    ) -> List[Recommendation]:
        """
        Tìm các công việc có nội dung (Vector SBERT) tương tự với job_id đầu vào.
        """
        
        # 1. Lấy Vector của Job gốc (Job đang xem)
        # Lưu ý: job_id truyền vào là String, trong DB là Binary -> Cần convert nếu cần
        # Nhưng class JobVector trong models.py đã map BinaryUUID nên query tự xử lý
        target_job_vector = db.query(JobVector).filter(JobVector.job_id == job_id).first()
        
        if not target_job_vector:
            print(f"[Engine] Không tìm thấy vector cho job {job_id}. Job này có thể chưa được train.")
            return []

        target_vec = np.array(target_job_vector.vector).reshape(1, -1) # Shape (1, 384)

        # 2. Lấy Vector của tất cả Job khác
        # (Lưu ý: Trừ chính nó ra)
        all_vectors_objs = db.query(JobVector).filter(JobVector.job_id != job_id).all()
        
        if not all_vectors_objs:
            return []

        # 3. Chuẩn bị dữ liệu tính toán
        other_vectors = []
        other_ids = []
        
        now = datetime.now()

        for jv in all_vectors_objs:
            str_jid = self._to_str(jv.job_id)
            
            # Lọc job hết hạn (nếu cần thiết)
            if self._job_is_expired(str_jid, now):
                continue
                
            other_vectors.append(jv.vector)
            other_ids.append(str_jid)

        if not other_vectors:
            return []

        # 4. Tính Cosine Similarity
        matrix = np.array(other_vectors) # Shape (N, 384)
        scores = cosine_similarity(target_vec, matrix)[0] # Mảng 1 chiều

        # 5. Sắp xếp và lấy Top K
        # Tạo list cặp (index, score)
        indexed_scores = list(enumerate(scores))
        indexed_scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for idx, score in indexed_scores[:limit]:
            # Chỉ lấy nếu độ tương đồng > 0.3 (tránh gợi ý rác)
            if score > 0.3:
                results.append(Recommendation(job_id=other_ids[idx], score=float(score)))
        
        return results