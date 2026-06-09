CREATE TABLE IF NOT EXISTS user_test_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    predicted_mbti VARCHAR(10) NOT NULL,
    confidence_score DOUBLE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    model_version VARCHAR(50) NOT NULL,
    probabilities_json LONGTEXT NULL,
    INDEX idx_user_test_history_user_id (user_id),
    INDEX idx_user_test_history_created_at (created_at),
    INDEX idx_user_test_history_model_version (model_version)
);
