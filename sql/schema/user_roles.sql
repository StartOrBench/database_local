CREATE TABLE user_roles(
  user_id UUID NOT NULL, 
  role_id BIGINT NOT NULL, 
  assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY (user_id, role_id),


  CONSTRAINT fk_user_id
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,

  CONSTRAINT fk_role_id
    FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE CASCADE


);
