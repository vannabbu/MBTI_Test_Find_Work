CREATE TABLE IF NOT EXISTS ml_prediction_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    prediction VARCHAR(10) NOT NULL,
    confidence DOUBLE NOT NULL,
    probabilities_json LONGTEXT NOT NULL,
    feature_payload_json LONGTEXT NOT NULL,
    raw_answers_json LONGTEXT NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    age INT NULL,
    gender VARCHAR(20) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_ml_prediction_results_user_id (user_id),
    INDEX idx_ml_prediction_results_model_version (model_version),
    INDEX idx_ml_prediction_results_created_at (created_at)
);
