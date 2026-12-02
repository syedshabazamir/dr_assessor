-- DR Assessor database schema (PostgreSQL)
-- Safe to run on your existing database: it only creates what is missing.
-- Run with:  psql -U postgres -h localhost -d dr_assessor -f dr_assessor.sql

CREATE TABLE IF NOT EXISTS app_users (
    user_id     SERIAL PRIMARY KEY,
    full_name   VARCHAR(150) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    password    TEXT NOT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS organizations (
    organization_id    SERIAL PRIMARY KEY,
    organization_name  VARCHAR(200) NOT NULL,
    industry           VARCHAR(150) NOT NULL,
    address            TEXT,
    contact_email      VARCHAR(255),
    created_by         INTEGER NOT NULL
                       REFERENCES app_users(user_id) ON DELETE CASCADE,
    created_at         TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS assessments (
    assessment_id         SERIAL PRIMARY KEY,
    user_id               INTEGER NOT NULL
                          REFERENCES app_users(user_id) ON DELETE CASCADE,
    organization_id       INTEGER NOT NULL
                          REFERENCES organizations(organization_id) ON DELETE CASCADE,
    readiness_percentage  NUMERIC(5,2) NOT NULL
                          CHECK (readiness_percentage BETWEEN 0 AND 100),
    risk_level            VARCHAR(20) NOT NULL,
    assessment_date       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orgs_created_by ON organizations(created_by);
CREATE INDEX IF NOT EXISTS idx_assess_user ON assessments(user_id);
CREATE INDEX IF NOT EXISTS idx_assess_org ON assessments(organization_id);

-- Stores each answer so the Results page can show category scores
-- and recommended improvements.
CREATE TABLE IF NOT EXISTS assessment_answers (
    answer_id       SERIAL PRIMARY KEY,
    assessment_id   INTEGER NOT NULL
                    REFERENCES assessments(assessment_id) ON DELETE CASCADE,
    question_index  INTEGER NOT NULL,
    answer          VARCHAR(10) NOT NULL
                    CHECK (answer IN ('yes', 'partial', 'no'))
);

CREATE INDEX IF NOT EXISTS idx_answers_assessment ON assessment_answers(assessment_id);