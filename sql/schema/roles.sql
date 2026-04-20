create table if not exists roles
(
  role_id BIGSERIAL PRIMARY KEY, 
  name VARCHAR(50) NOT NULL UNIQUE, -- 'ADMIN' 'USER' 'SERVICE' 
  description VARCHAR(255),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


