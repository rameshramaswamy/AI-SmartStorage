-- 1. Enable RLS on Tables
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE files ENABLE ROW LEVEL SECURITY;

-- 2. Create Policy for PROJECTS
-- A user can see a project if they own it OR if they are a Super Admin
CREATE POLICY project_access_policy ON projects
    FOR ALL
    USING (
        owner_id::text = current_setting('app.current_user_id', true)
        OR 
        current_setting('app.current_user_role', true) = 'super_admin'
    );

-- 3. Create Policy for FILES
-- A user can see files if they own the project the file belongs to
-- (Access requires joining through Vault -> Project, which is complex in RLS, 
--  so we often simplify by checking uploader_id or denormalizing project_id to files)
-- For this Phase, we stick to simple ownership:
CREATE POLICY file_access_policy ON files
    FOR ALL
    USING (
        uploader_id::text = current_setting('app.current_user_id', true)
    );