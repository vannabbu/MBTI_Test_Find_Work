from dbs.connection import db


class UserTestHistory(db.Model):
    __tablename__ = 'user_test_history'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, index=True, nullable=False)
    predicted_mbti = db.Column(db.String(10), nullable=False)
    confidence_score = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.current_timestamp(), nullable=False)
    model_version = db.Column(db.String(50), nullable=False)
    probabilities_json = db.Column(db.Text, nullable=True)

    def __init__(self, user_id, predicted_mbti, confidence_score, model_version, probabilities_json=None):
        self.user_id = user_id
        self.predicted_mbti = predicted_mbti
        self.confidence_score = confidence_score
        self.model_version = model_version
        self.probabilities_json = probabilities_json
