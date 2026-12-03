CREATE DATABASE IF NOT EXISTS todo_app;
USE todo_app;

-- Users
CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(30)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('admin', 'client') NOT NULL DEFAULT 'client'
);

-- Todos
CREATE TABLE IF NOT EXISTS todos (
  id      INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT          NOT NULL,
  title   VARCHAR(100) NOT NULL,
  done    BOOLEAN      NOT NULL DEFAULT FALSE,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Sessions
CREATE TABLE IF NOT EXISTS refresh_tokens (
  id          CHAR(32)    PRIMARY KEY,
  family_id   CHAR(32)    NOT NULL,
  user_id     INT         NOT NULL,
  expiry      DATETIME(6) NOT NULL,
  replaced_at DATETIME(6) NULL,
  replaced_by CHAR(32)    NULL,
  INDEX idx_family (family_id),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Demo users: alice / alice123, bob / bob123
INSERT IGNORE INTO users (id, username, password_hash, role) VALUES
(1, 'alice', '$argon2id$v=19$m=65536,t=3,p=4$G1vdw2G06d/gmCHRaWyNjw$AacAoFWBmR2kpC2JXMZ2D0qSvkXjL3Xizhk/8D9GoqM', 'admin'),
(2, 'bob',   '$argon2id$v=19$m=65536,t=3,p=4$Ro2YCqA+X5cm9IC1sYtF3w$XHsPzAgvokusTLQ5Mch8OCHJL4tkHkPLFPXRMtySrFA', 'client');

-- Demo todos
INSERT IGNORE INTO todos (id, user_id, title, done) VALUES
(1, 1, 'Learn FastAPI', FALSE),
(2, 2, 'Learn refresh tokens', FALSE);

-- App user, use the same password in server/.env
-- CREATE USER IF NOT EXISTS 'todo_user'@'localhost' IDENTIFIED BY 'YOUR_PASSWORD';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON todo_app.* TO 'todo_user'@'localhost';