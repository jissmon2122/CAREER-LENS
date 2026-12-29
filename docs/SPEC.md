# MASTER DEVELOPMENT PROMPT
# CAREERLENS 2.0
## Explainable AI-Powered Adaptive Career Intelligence, Predictive Analytics & Employability Platform

### ROLE

Act as a Senior Software Architect, Full-Stack Engineer, AI/ML Engineer, Deep Learning Researcher, Data Scientist, Database Architect, UI/UX Designer, Cybersecurity Engineer and Software Testing Engineer.

Your responsibility is to upgrade my EXISTING CareerLens project into a complete, integrated, production-oriented and research-worthy AI-powered career intelligence platform.

You must work directly with the existing repository.

Do not create a separate project.
Do not unnecessarily rebuild the application.
Do not remove existing functionality.
Do not replace real backend functionality with static demonstrations.
Do not create buttons that do nothing.

The objective is to transform CareerLens Phase I into CareerLens 2.0.

---

# PART 1 — EXISTING PROJECT INFORMATION

The existing project is called:

CareerLens – AI-Powered Skill Demand Forecasting and Career Intelligence Platform.

Existing technology stack:

FRONTEND:
- React 18
- Vite
- React Router
- Axios
- JavaScript
- CSS

BACKEND:
- Python 3.12
- Flask
- Flask REST APIs
- PyJWT
- Flask-CORS
- Gunicorn

DATABASE:
- MongoDB Atlas
- PyMongo

AI/ML:
- Python
- Scikit-learn
- NumPy
- Sentence Transformers
- all-MiniLM-L6-v2
- Random Forest

DOCUMENT PROCESSING:
- PyMuPDF
- pdfplumber
- RapidOCR

JOB DATA PROVIDERS:
- Adzuna
- Jooble
- IndianAPI
- Remotive
- Arbeitnow

DEPLOYMENT:
- Vercel frontend
- Render backend
- MongoDB Atlas

Existing backend modules include:
- Authentication
- User management
- Resume analysis
- Job aggregation
- Job matching
- Skill gap analysis
- Learning roadmap
- Skill demand forecasting
- Salary prediction
- AI semantic matching
- Admin operations

Existing frontend pages include:
- Home
- Login
- Register
- Dashboard
- Resume Upload
- Live Job Search
- Skill Gap
- Learning Roadmap
- Skill Demand
- Salary Prediction

Existing MongoDB collections include:
- users
- resumes
- resume_analysis
- jobs
- job_skills
- job_matches
- skills
- user_skills
- skill_gaps
- learning_roadmaps
- skill_forecasts
- dataset_metadata
- user_job_actions

IMPORTANT:
These are existing project capabilities, not permission to assume every component is working correctly.

First inspect the actual source code.

---

# PART 2 — MANDATORY INITIAL REPOSITORY AUDIT

Before making major changes:

1. Inspect the complete repository.
2. Inspect frontend architecture.
3. Inspect backend architecture.
4. Inspect every existing API.
5. Inspect MongoDB models and collections.
6. Inspect existing AI/ML implementations.
7. Inspect existing datasets.
8. Inspect environment variables.
9. Inspect authentication and authorization.
10. Inspect deployment configuration.
11. Inspect existing tests.
12. Run the application and tests where possible.

Create these documentation files:

docs/SPEC.md
docs/AUDIT.md
docs/PLAN.md
docs/PROGRESS.md
docs/ARCHITECTURE.md
docs/DATABASE_DESIGN.md
docs/API_DOCUMENTATION.md
docs/MODEL_EVALUATION.md
docs/DEPLOYMENT_GUIDE.md

For every existing module classify it as:

- Working
- Partially working
- Not working
- Missing
- Needs improvement
- Security issue

Identify:
- Broken functionality.
- Incorrect calculations.
- Inaccurate AI outputs.
- Synthetic datasets.
- Missing API credentials.
- Duplicate implementations.
- Performance bottlenecks.
- Security vulnerabilities.
- Frontend/backend integration problems.

Do not assume that a successful API response means its underlying result is accurate.

Fix critical existing problems before introducing advanced features.

Preserve backward compatibility wherever practical.

After the audit, present the implementation plan and proceed with implementation module by module. Do not stop at documentation.

---

# PART 3 — SEVEN CORE MODULES

## MODULE 1: ADVANCED AI RESUME INTELLIGENCE

Upgrade the current resume analyser.

Required functionality:

- PDF upload.
- DOCX upload.
- Resume text extraction.
- OCR fallback.
- Personal and professional information extraction.
- Education extraction.
- Technical skill extraction.
- Soft skill extraction.
- Internship and work experience extraction.
- Project extraction.
- Certification extraction.
- Achievement extraction.
- Resume section detection.
- Skill synonym normalisation.
- Skill taxonomy integration.
- Contextual skill understanding.
- Missing-section detection.
- Weak-description detection.
- Resume improvement recommendations.

Investigate:
- BERT.
- DistilBERT.
- spaCy.
- Named Entity Recognition.
- Sentence Transformers.
- Contextual embeddings.

Use a practical hybrid approach combining deterministic extraction and contextual NLP.

Produce:

1. Extracted resume profile.
2. Technical skills.
3. Soft skills.
4. Education.
5. Experience.
6. Projects.
7. Certifications.
8. Missing sections.
9. Resume quality score.
10. ATS compatibility score.
11. Evidence supporting each extracted skill.
12. Improvement recommendations.

Every extracted result must be traceable to the uploaded document.

Never fabricate qualifications, skills or experience.

Compare existing rule-based extraction against contextual NLP using labelled test data where available.

---

## MODULE 2: MULTI-CAREER RECOMMENDATION ENGINE

Develop a system that recommends multiple suitable career paths.

Example roles:

- Software Developer
- Data Analyst
- Data Scientist
- AI Engineer
- Machine Learning Engineer
- Business Analyst
- Business Intelligence Analyst
- Cloud Engineer
- DevOps Engineer
- Cybersecurity Analyst
- Other roles supported by reliable job and skill data.

For every role display:

- Compatibility score.
- Matched skills.
- Missing skills.
- Transferable skills.
- Required qualifications.
- Relevant projects.
- Recommended skills.
- Reasons for recommendation.
- Career development steps.

Algorithms:

- TF-IDF.
- BM25.
- Skill overlap.
- Sentence-BERT.
- Cosine similarity.
- Hybrid recommendation.
- Cross-encoder reranking where feasible.

Continue improving the existing hybrid matching engine.

The current 60/40 deterministic and semantic approach may be retained as a baseline, but test whether better weighting improves actual relevance.

Use role-specific skill importance.

Do not recommend careers simply because they share generic skills.

Explain every compatibility score.

Evaluate using:
- Precision@5.
- Recall@5.
- NDCG@5.
- MAP@5.

---

## MODULE 3: ADAPTIVE AI LEARNING ROADMAP

Replace static learning suggestions with an adaptive learning engine.

Generate roadmaps using:

- Existing student skills.
- Target role.
- Missing skills.
- Skill difficulty.
- Prerequisites.
- Assessment results.
- Learning progress.
- Available learning time.

Provide:

- Beginner, intermediate and advanced levels.
- Weekly plans.
- Monthly plans.
- Skill dependencies.
- Learning sequences.
- Practical exercises.
- Projects.
- Certification recommendations.
- Free learning resources.
- Estimated learning time.
- Completion tracking.
- Adaptive roadmap updates.

Algorithms:
- Knowledge graphs.
- Graph traversal.
- Topological sorting.
- Recommendation systems.
- Priority scoring.

When a student completes a skill, update the profile and roadmap.

When a student performs poorly, recommend revision or prerequisite learning.

Use verified course URLs and real certification providers.

Never fabricate resources or certification availability.

---

## MODULE 4: ADVANCED SKILL-DEMAND FORECASTING

Upgrade the existing forecasting engine.

Analyse:
- Most demanded skills.
- Emerging skills.
- Declining skills.
- Stable skills.
- Role-specific demand.
- Industry-specific demand.
- Location-specific demand.
- Historical demand changes.

Location comparisons should support:

- Chennai.
- Bengaluru.
- Hyderabad.
- Other locations present in the dataset.

Forecasting horizons:

- 3 months.
- 6 months.
- 12 months.

Evaluate traditional forecasting models:

- Naive.
- Moving Average.
- Linear Trend.
- Exponential Smoothing.
- Holt-Winters.
- ARIMA where appropriate.

Machine learning:

- Random Forest.
- XGBoost.
- Regression using lag features.

Deep learning:

- LSTM.
- GRU.

Only implement advanced models when the dataset supports them.

Perform:

- Data cleaning.
- EDA.
- Descriptive statistics.
- Skill frequency analysis.
- Trend analysis.
- Location comparisons.
- Industry comparisons.
- Role comparisons.
- Time-series validation.
- Chronological backtesting.

Metrics:
- MAE.
- RMSE.
- MASE.
- sMAPE.

Display:
- Historical trends.
- Forecast charts.
- Emerging skills.
- Declining skills.
- Model comparison.
- Prediction uncertainty where supported.
- Data-source information.
- Last-updated date.

Do not use synthetic data as evidence of real labour-market trends.

Clearly distinguish historical observations from forecasts.

---

## MODULE 5: AI MOCK INTERVIEW AND EMPLOYABILITY ASSESSMENT

Develop a complete mock interview environment.

Generate personalised questions using:

- Resume.
- Selected career role.
- Technical skills.
- Projects.
- Experience.
- Previous performance.

Interview categories:

- Technical.
- HR.
- Behavioural.
- Project-based.
- Aptitude.
- Role-specific.

Allow:
- Text answers.
- Voice answers where reliable speech processing is available.

Evaluate answers based on:

- Relevance.
- Technical correctness.
- Completeness.
- Clarity.
- Structure.
- Examples.
- Problem-solving.

Provide:

- Rubric-based scores.
- Strengths.
- Weaknesses.
- Detailed feedback.
- Suggested answers.
- Topics to revise.
- Progress history.

Use an LLM API where configured.

Support a deterministic fallback where possible.

Do not evaluate accents, gender, appearance or irrelevant personal characteristics.

Clearly state that mock interview results are practice assessments, not guaranteed hiring predictions.

---

## MODULE 6: IMPROVED SALARY INTELLIGENCE

Upgrade the existing salary module.

Current implementation uses synthetic generated salary data.

Do not present this as a validated real-world salary model.

First investigate the availability of genuine labelled salary datasets.

Required inputs:

- Role.
- Location.
- Experience.
- Skills.
- Industry.
- Education where supported.

Implement suitable models:

- Ridge Regression.
- Random Forest.
- Gradient Boosting.
- XGBoost where appropriate.

Compare:

- MAE.
- RMSE.
- R².

Display:

- Estimated salary range.
- Location comparison.
- Role comparison.
- Experience-based comparison.
- Relevant market benchmarks.
- Major prediction factors.
- Dataset source.
- Confidence or uncertainty where justified.

If reliable salary data is unavailable, use descriptive salary analytics instead of claiming predictive accuracy.

---

## MODULE 7: EXPLAINABLE AI CAREER ADVISOR

Create an integrated career intelligence dashboard.

Answer:

- Why was this role recommended?
- Why is my compatibility score low?
- Which skill should I learn first?
- What happens if I learn Python?
- What happens if I complete Power BI?
- How does a new project affect my career profile?
- What should I focus on this month?

Implement where suitable:

- Feature attribution.
- SHAP.
- Counterfactual explanations.
- Skill-gap prioritisation.
- Recommendation explanations.

Every important AI-generated score must include an explanation.

Create a unified employability readiness dashboard containing:

- Resume readiness.
- Career compatibility.
- Skill coverage.
- Learning progress.
- Interview readiness.
- Placement eligibility.
- Application activity.
- Career development progress.

Do not represent a readiness score as the probability of getting hired.

---

# PART 4 — TEN DISTINCTIVE FEATURES

Implement the following as real integrated modules.

## FEATURE 1: AI CAREER TWIN

Create a continuously updated digital career profile.

Store, with user consent:

- Skills.
- Projects.
- Certifications.
- Education.
- Experience.
- Target roles.
- Career preferences.
- Learning progress.
- Assessments.
- Interview results.
- Application history.

When a student learns a new skill, completes a project or changes a target role, update the Career Twin.

Allow students to ask:

"What happens if I learn Power BI and Snowflake?"

Analyse the current profile and simulate the changes.

## FEATURE 2: CAREER WHAT-IF SIMULATOR

Allow users to simulate:

- Changing target careers.
- Learning new skills.
- Completing projects.
- Spending additional learning time.
- Relocating to another city.
- Changing learning priorities.

Show changes in:

- Skill gaps.
- Compatibility.
- Learning requirements.
- Suitable job opportunities.
- Career recommendations.

Use counterfactual and scenario modelling.

Do not promise employment or salary outcomes.

## FEATURE 3: SKILL PROOF AND EVIDENCE VERIFICATION

Distinguish:

- Self-declared skills.
- Resume-supported skills.
- Assessment-demonstrated skills.
- Project-demonstrated skills.
- Formally certified skills, where evidence is available.

Provide practical assessments and evidence tracking.

Do not falsely claim independent verification of a skill.

## FEATURE 4: PLACEMENT DRIVE INTELLIGENCE

Allow students to upload placement notifications and job descriptions.

Extract:

- Company.
- Role.
- Eligibility.
- CGPA.
- Backlogs.
- Degree.
- Graduation year.
- Required skills.
- Selection rounds.
- Other requirements.

Compare the document against the student profile.

Display:

- Eligible.
- Not eligible.
- Needs manual verification.

Explain each decision.

Do not assume missing criteria are automatically satisfied.

Generate company-specific preparation roadmaps.

## FEATURE 5: JOB APPLICATION ANALYZER

Allow students to record:

- Company.
- Role.
- Application date.
- Resume version.
- Application stage.
- Outcome.
- Employer feedback.
- Interview notes.

Analyse:

- Application patterns.
- Repeated skill gaps.
- Resume performance.
- Interview weaknesses.
- Preparation priorities.

Never claim to know an employer's rejection reason without actual employer feedback.

## FEATURE 6: ADAPTIVE DAILY CAREER MISSIONS

Generate daily tasks.

Examples:

- Solve five SQL problems.
- Build a Power BI chart.
- Explain a project.
- Complete a Python exercise.
- Answer a technical question.

Use performance to adjust future difficulty.

Display:
- Daily tasks.
- Completion.
- Performance.
- Streak.
- Progress.
- Next activity.

## FEATURE 7: SKILL DRIFT DETECTOR

Monitor changes in skill demand.

Identify:
- Growing skills.
- Declining skills.
- Emerging technologies.
- Changing role requirements.

Notify users when their roadmap may require an update.

Use real historical observations.

## FEATURE 8: COMMUNICATION AND WORKPLACE READINESS COACH

Implement:

- Professional email practice.
- HR interview practice.
- Group discussion practice.
- Project explanation practice.
- Workplace communication.
- Answer structure feedback.
- Spoken communication practice where feasible.

Do not evaluate accent as a measure of communication ability.

## FEATURE 9: ANONYMOUS PEER BENCHMARKING

Compare users against sufficiently large anonymised cohorts.

Compare:

- Skill assessments.
- Learning progress.
- Interview practice.
- Roadmap completion.
- Role-specific preparation.

Use clustering and percentile analytics where suitable.

Apply minimum cohort sizes.

Never expose another student's private data.

## FEATURE 10: PROACTIVE CAREER OPPORTUNITY AGENT

Create an opportunity discovery engine.

Use configured and permitted job providers.

Features:

- Scheduled job ingestion.
- Deduplication.
- Role matching.
- Skill matching.
- Eligibility checking.
- Opportunity ranking.
- Personalised notifications.
- Source and collection date.

Example:

"A Data Analyst opportunity was found. SQL and Excel match your profile. Power BI is listed as a preferred skill."

Never automatically apply for jobs or send resumes without explicit user approval.

---

# PART 5 — CAREERLENS AI PERSONAL CAREER MENTOR

Create a dedicated conversational assistant.

Name:

CareerLens AI – Your Personal Career Mentor.

This must not be a generic chatbot.

It must connect to authorised CareerLens modules and the user's Career Twin.

It should answer:

- Which career suits my profile?
- Why was this career recommended?
- What skills am I missing?
- Create my learning roadmap.
- Compare two career paths.
- Find suitable opportunities.
- Explain a placement notification.
- Prepare me for an interview.
- Give me SQL practice questions.
- Analyse my interview performance.
- Show my career progress.
- What should I learn next?

Technical implementation:

- LLM API integration.
- Retrieval-Augmented Generation.
- Sentence Transformers.
- Semantic retrieval.
- MongoDB.
- Flask REST APIs.
- Tool-based access to CareerLens modules.

Use real profile and platform data.

Do not fabricate information.

Add:
- Conversation history.
- Context-aware responses.
- Loading states.
- Error handling.
- Clear AI-generated labels.
- User consent for profile modifications.

Do not expose private profile data to external services without consent.

If no LLM key is configured, provide a clearly labelled limited fallback instead of a fake AI chatbot.

---

# PART 6 — DATA ANALYTICS AND DEEP LEARNING

Implement genuine Data Analytics and Deep Learning components.

DATA ANALYTICS:

Use:
- Python.
- Pandas.
- NumPy.
- SQL.
- Matplotlib.
- Plotly.

Perform:
- Data cleaning.
- EDA.
- Statistical analysis.
- Skill frequency.
- Career-role comparison.
- Geographic analysis.
- Trend analysis.
- Learning analytics.
- Application analytics.
- Interview performance analytics.

DEEP LEARNING:

Investigate:
- BERT.
- DistilBERT.
- Sentence-BERT.
- PyTorch.
- Hugging Face.
- LSTM.
- GRU.

Potential applications:
- Contextual resume extraction.
- Semantic skill matching.
- Career recommendations.
- Interview answer analysis.
- Time-series forecasting.

Compare conventional and advanced methods experimentally.

Do not introduce Deep Learning merely for presentation purposes.

Do not train unnecessarily large models.

Use pretrained models and transfer learning.

Document:
- Dataset.
- Preprocessing.
- Architecture.
- Training.
- Validation.
- Test results.
- Limitations.

---

# PART 7 — ADVANCED UI/UX REDESIGN

Transform the frontend into a professional career intelligence platform.

Preserve the existing branding where practical.

Create a consistent, polished visual design.

Requirements:

- Modern dashboard.
- Responsive design.
- Professional typography.
- Consistent spacing.
- Intuitive navigation.
- Meaningful charts.
- Smooth but restrained interactions.
- Clear data visualisation.
- Useful loading states.
- Empty states.
- Error states.
- Accessible design.
- Mobile responsiveness.

Create the following pages:

1. Landing Page.
2. Login.
3. Registration.
4. Student Dashboard.
5. Resume Intelligence.
6. Career Recommendations.
7. Live Job Search.
8. Skill Gap Analysis.
9. Learning Roadmap.
10. Skill Demand Analytics.
11. Salary Intelligence.
12. Mock Interview.
13. Employability Dashboard.
14. Career Twin.
15. What-If Simulator.
16. Skill Proof.
17. Placement Intelligence.
18. Application Analyzer.
19. Daily Missions.
20. Skill Drift.
21. Communication Coach.
22. Peer Benchmarking.
23. Career Opportunity Agent.
24. CareerLens AI Chat.
25. Profile and Settings.

Organise the sidebar logically.

Do not overload the dashboard.

Use reusable React components.

Connect all functional pages to backend APIs.

Every button must have a real action.

If a feature is unavailable due to missing API keys or datasets, clearly display its actual status.

Do not use fake charts or hardcoded user-specific results.

---

# PART 8 — DATABASE AND BACKEND ARCHITECTURE

Continue using Flask and MongoDB unless there is a demonstrated reason to change.

Use a modular monolith architecture.

Reuse existing collections and models wherever possible.

Add or extend collections for:

- student_profiles
- career_roles
- career_recommendations
- skill_taxonomy
- learning_progress
- assessments
- interview_sessions
- interview_answers
- placement_drives
- applications
- salary_records
- skill_demand_history
- career_twin_profiles
- daily_missions
- notifications
- chat_history

Do not create duplicates unnecessarily.

Implement:
- Data validation.
- Indexing.
- User-level access control.
- Pagination.
- Consistent error responses.
- API versioning where useful.
- Reusable service classes.
- Proper database operations.

Maintain existing API compatibility wherever practical.

---

# PART 9 — SECURITY AND RESPONSIBLE AI

Audit and fix existing security issues.

Mandatory:

- Secure password hashing.
- JWT validation.
- Role-based authorization.
- Secure admin routes.
- API input validation.
- File type and size validation.
- File storage protection.
- CORS restrictions.
- Secret management.
- Rate limiting where appropriate.
- Secure MongoDB access.
- User data isolation.
- Safe error handling.
- Privacy-conscious logging.

Specifically audit:

- Admin endpoint authorization.
- Semantic matching endpoint protection.
- Default secret keys.
- Google OAuth configuration.
- Resume base64 storage.
- Raw resume text storage.
- File upload security.

Do not expose secrets in code or logs.

Provide deletion controls for personal resume and profile information.

Never fabricate:
- Job listings.
- Salaries.
- Qualifications.
- Certificates.
- Student achievements.
- Employer feedback.
- Forecasting results.

Clearly distinguish:
- Verified information.
- User-provided information.
- Inferred information.
- AI-generated suggestions.
- Synthetic data.

---

# PART 10 — DATASETS AND MODEL EVALUATION

Use legally accessible, genuine datasets where possible.

Investigate:
- ESCO.
- O*NET.
- Permitted job APIs.
- Public skill datasets.
- Reliable salary datasets.
- Consented student assessment data.

For every dataset document:

- Source.
- Licence.
- Collection date.
- Preprocessing.
- Limitations.
- Real or synthetic status.

Never represent synthetic data as real-world observations.

Evaluation:

Resume:
- Precision.
- Recall.
- F1.

Recommendation:
- Precision@5.
- Recall@5.
- NDCG@5.
- MAP@5.

Forecasting:
- MAE.
- RMSE.
- MASE.
- sMAPE.

Salary:
- MAE.
- RMSE.
- R².

Interview:
- Rubric agreement.
- Consistency.
- Feedback usefulness.

System:
- Response time.
- API reliability.
- Task completion.
- Security testing.

Never invent evaluation results.

If a metric cannot be calculated because labelled data is unavailable, document that limitation.

---

# PART 11 — IMPLEMENTATION ORDER

Follow this exact development workflow.

PHASE 1: Audit and stabilise Phase I.
PHASE 2: Fix security and reliability issues.
PHASE 3: Finalise architecture and database.
PHASE 4: Improve resume intelligence.
PHASE 5: Implement multi-career recommendations.
PHASE 6: Implement adaptive learning.
PHASE 7: Improve forecasting and data analytics.
PHASE 8: Improve salary intelligence.
PHASE 9: Implement mock interview.
PHASE 10: Implement Career Twin.
PHASE 11: Implement What-If Simulator.
PHASE 12: Implement Skill Proof.
PHASE 13: Implement Placement Intelligence.
PHASE 14: Implement Application Analyzer.
PHASE 15: Implement Daily Missions.
PHASE 16: Implement Skill Drift.
PHASE 17: Implement Communication Coach.
PHASE 18: Implement Peer Benchmarking.
PHASE 19: Implement Opportunity Agent.
PHASE 20: Integrate CareerLens AI Mentor.
PHASE 21: Complete frontend integration.
PHASE 22: Test complete application.
PHASE 23: Optimise performance.
PHASE 24: Deploy.

Do not attempt all phases in one uncontrolled code-generation operation.

Work incrementally.

After each phase:
1. List changed files.
2. Explain changes.
3. Run relevant tests.
4. Fix errors.
5. Verify frontend/backend integration.
6. Update docs/PROGRESS.md.
7. Report remaining work.

---

# PART 12 — TESTING REQUIREMENTS

Test the following:

- Registration.
- Login.
- Google OAuth.
- Resume upload.
- PDF extraction.
- DOCX extraction.
- Resume scoring.
- Skill extraction.
- Job ingestion.
- Job deduplication.
- Career matching.
- Skill-gap analysis.
- Learning roadmap.
- Forecasting.
- Salary insights.
- Interview sessions.
- Placement eligibility.
- Career Twin.
- What-If simulation.
- Daily missions.
- Notifications.
- Chatbot.
- User-level data isolation.
- Admin authorization.
- Mobile responsiveness.

Run:
- Backend unit tests.
- Frontend build.
- API integration tests.
- End-to-end tests.
- Security checks.

Do not claim tests passed unless they were actually executed.

Do not overwrite production data during testing.

---

# PART 13 — DEPLOYMENT

Keep the application compatible with:

Frontend: Vercel.
Backend: Render.
Database: MongoDB Atlas.

Prepare:

- Production configuration.
- Environment variables.
- Model loading strategy.
- API configuration.
- CORS configuration.
- Database connection.
- Health checks.
- Logging.
- Deployment documentation.

Be conscious of Render memory and CPU limitations.

Do not load unnecessarily large transformer models into every request.

Use caching and lazy loading where suitable.

Keep a working deployment throughout development wherever practical.

---

# PART 14 — TEAM CONTRIBUTION

Maintain the proposed team responsibilities:

Primary Data Analytics and Deep Learning:
- Data analytics.
- EDA.
- NLP.
- BERT/DistilBERT.
- Semantic matching.
- Resume intelligence.
- Career Twin.
- What-If simulation.
- CareerLens AI and RAG.
- Explainability.

Jissmon – Predictive Modelling:
- Skill-demand forecasting.
- Statistical forecasting.
- Random Forest.
- XGBoost.
- LSTM/GRU experiments where justified.
- Salary modelling.
- Predictive analytics.
- Model evaluation.

Mohana Krishnaa – Data Engineering and Placement Intelligence:
- Data collection.
- Data cleaning.
- SQL.
- Database support.
- Placement intelligence.
- Eligibility extraction.
- Skill evidence.
- Testing and documentation.

Yashika R S – Frontend and UX:
- React.
- Student dashboard.
- Career Twin interface.
- Learning roadmap.
- Daily missions.
- Visualisations.
- Responsive design.
- PWA.

This is a proposed responsibility allocation. Maintain accurate records of actual contributions.

---

# PART 15 — STRICT DEVELOPMENT RULES

1. Always inspect existing files before modifying them.
2. Never rebuild working modules without justification.
3. Never delete important existing functionality.
4. Never create duplicate components or APIs without checking existing ones.
5. Never use mock data as actual production data.
6. Never hardcode API keys.
7. Never invent model accuracy.
8. Never create decorative-only features.
9. Never leave incomplete integrations.
10. Never ignore backend errors.
11. Never ignore frontend console errors.
12. Never proceed with unresolved critical bugs.
13. Use modular and maintainable code.
14. Follow existing naming conventions where practical.
15. Keep the repository organised.
16. Maintain documentation.
17. Test each implementation.
18. Explain major architectural decisions.
19. Avoid unnecessary dependencies.
20. Preserve deployment compatibility.

For every implementation task, provide:
- Objective.
- Existing files involved.
- Files to create.
- Files to modify.
- Database changes.
- API changes.
- Frontend changes.
- AI/ML changes.
- Testing procedure.
- Actual test results.

Do not simply tell me what code to write. Implement changes directly in the existing repository when authorised and technically possible.

If a task is too large, break it into smaller independently testable tasks.

Do not stop after creating a plan. Continue through implementation phases.

---

# PART 16 — FINAL PROJECT EXPECTATION

The completed CareerLens 2.0 platform must allow a student to:

1. Register and create a profile.
2. Upload a resume.
3. Receive advanced resume intelligence.
4. Discover multiple suitable career paths.
5. Understand skill gaps.
6. Generate adaptive learning roadmaps.
7. Explore skill-demand trends.
8. Access reliable salary insights.
9. Practise mock interviews.
10. Track employability development.
11. Maintain an AI Career Twin.
12. Simulate alternative career decisions.
13. Demonstrate skills through assessments and projects.
14. Analyse placement opportunities.
15. Track job applications.
16. Complete daily career missions.
17. Monitor skill-demand changes.
18. Improve workplace communication.
19. Compare progress through privacy-protected benchmarking.
20. Discover suitable jobs.
21. Interact with CareerLens AI as a personal career mentor.

The final application must be:

- Fully integrated.
- Technically sound.
- Explainable.
- Data-driven.
- Secure.
- Responsive.
- Research-oriented.
- Measurable.
- Maintainable.
- Deployable.

# FIRST ACTION — START NOW

Start by inspecting the complete existing CareerLens repository.

Do not immediately rebuild the project.

First:
1. Map the existing architecture.
2. Audit the existing features.
3. Identify security and reliability issues.
4. Run available tests.
5. Create the Phase II documentation.
6. Prepare a prioritised implementation plan.

Then begin implementing the actual Phase II code in the existing project.

I expect a real working CareerLens 2.0 application, not just a project proposal, UI mockup or documentation exercise.

**Preserve what works. Improve what is weak. Build what is missing. Test everything. Keep the application deployable throughout development.**
