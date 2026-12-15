CREATE DATABASE IF NOT EXISTS todo_app;
USE todo_app;

CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(30)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('admin', 'client') NOT NULL DEFAULT 'client',
  created_at    DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

CREATE TABLE IF NOT EXISTS categories (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(50) NOT NULL,
  user_id    INT         NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  UNIQUE KEY uq_category_name (name),
  --On delete cascade: if user is deleted, all their categories are deleted
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS todos (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  user_id     INT          NOT NULL,
  category_id INT          NULL,
  title       VARCHAR(100) NOT NULL,
  done        BOOLEAN      NOT NULL DEFAULT FALSE,
  created_at  DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  --On delete cascade: if user is deleted, all their todos are deleted
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  --On delete set null: if category is deleted, the category_id in todos is set to null
  FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS refresh_tokens (
  id          CHAR(32)    PRIMARY KEY,
  family_id   CHAR(32)    NOT NULL,
  user_id     INT         NOT NULL,
  expiry      DATETIME(6) NOT NULL,
  replaced_at DATETIME(6) NULL,
  replaced_by CHAR(32)    NULL,
  created_at  DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX idx_family (family_id), --speed up queries for token families
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE --deleted all related users when user is deleted
);

--alice / alice123, bob / bob123
INSERT IGNORE INTO users (id, username, password_hash, role) VALUES
(2, 'alice', '$argon2id$v=19$m=65536,t=3,p=4$G1vdw2G06d/gmCHRaWyNjw$AacAoFWBmR2kpC2JXMZ2D0qSvkXjL3Xizhk/8D9GoqM', 'client'),
(3, 'bob',   '$argon2id$v=19$m=65536,t=3,p=4$Ro2YCqA+X5cm9IC1sYtF3w$XHsPzAgvokusTLQ5Mch8OCHJL4tkHkPLFPXRMtySrFA', 'client');

INSERT IGNORE INTO todos (id, user_id, title, done) VALUES
(1, 2, 'Learn FastAPI', FALSE),
(2, 3, 'Learn refresh tokens', FALSE);
