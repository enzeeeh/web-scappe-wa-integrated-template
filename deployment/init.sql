-- Database initialization script
-- This script runs when the PostgreSQL container starts for the first time

-- Create database if it doesn't exist
CREATE DATABASE scraper_db;

-- Connect to the database
\c scraper_db;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create indexes for better performance (these will be created by SQLAlchemy, but we can pre-create them)
-- Note: Tables will be created by the backend application using SQLAlchemy

-- Create a user for the application (if needed)
-- This is usually handled by the environment variables, but we can add additional setup here

-- Set timezone
SET timezone = 'UTC';