# CareerLens 2.0 Database Design (MongoDB Atlas)

All personal-data collections store `user_id` as a string and are strictly scoped to the authenticated user on every read/write/delete.

## Existing Phase I Collections
- `users`: account credentials (hashed password or Google OAuth), `role` (`student` default; `admin` only via DB/ops), profile fields.
- `resumes`: uploaded PDF/DOCX metadata, `file_data_base64`, `original_filename`, `user_id`.
- `resume_analysis`: `technical_skills`, `soft_skills`, `education`, `work_experience`, `projects`, `certifications`, `skill_evidence`, `missing_sections`, `weak_descriptions`, `resume_score`, `ats_score`, `validation_status`.
- `jobs`: aggregated postings from Adzuna / Jooble / IndianAPI / Remotive / Arbeitnow (`is_live`, `title`, `company`, `location`, `posted_at`, `required_skills`, `provider`).
- `job_skills`, `job_matches`, `skills`, `user_skills`, `skill_gaps`, `learning_roadmaps`, `skill_forecasts`, `dataset_metadata`, `user_job_actions`.

## Added Phase II Collections
| Collection | Model Class | Key Fields | Privacy / Ownership |
| --- | --- | --- | --- |
| `career_recommendations` | `CareerRecommendationModel` | `user_id`, `method`, `recommendations`, `created_at` | Owner-scoped |
| `learning_progress` | `LearningProgressModel` | `user_id`, `skill_key`, `skill`, `status`, `source="learner_progress"` | Owner-scoped; kept separate from resume skills |
| `assessments` | `AssessmentModel` | `user_id`, `skill`, `score`, `notes`, `created_at` | Owner-scoped; aggregated anonymously only when cohort ≥ 10 |
| `interview_sessions` | `InterviewSessionModel` | `user_id`, `role_id`, `category`, `questions`, `evaluator_mode` | Owner-scoped |
| `interview_answers` | `InterviewAnswerModel` | `user_id`, `session_id`, `question`, `answer`, `overall_score`, `rubric` | Owner-scoped |
| `career_twin_profiles` | `CareerTwinModel` | `user_id`, `consent_granted`, `target_roles`, `declared_skills` | Owner-scoped; user-deletable |
| `placement_drives` | `PlacementDriveModel` | `user_id`, `parsed_notice`, `evaluation` (`Met`/`Not met`/`Could not determine`) | Owner-scoped |
| `applications` | `ApplicationModel` | `user_id`, `company`, `role`, `stage`, `outcome`, `employer_feedback` | Owner-scoped; deletable |
| `daily_missions` | `DailyMissionModel` | `user_id`, `mission_id`, `completed`, `completed_date` | Owner-scoped |
| `notifications` | `NotificationModel` | `user_id`, `message`, `read` | Owner-scoped |
| `chat_history` | `ChatHistoryModel` | `user_id`, `user_message`, `assistant_reply`, `mode` | Owner-scoped |

## Static Curated Data Files (Version-Controlled)
- `backend/app/data/career_roles.json` — 10 canonical career roles and role-specific weighted skills.
- `backend/app/data/verified_resources.json` — prerequisite DAG + verified official HTTPS documentation/provider URLs.
