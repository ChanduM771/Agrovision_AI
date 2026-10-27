class ModelNotTrainedError(Exception):
    """Raised by a pipeline stage whose weights don't exist yet in
    apps/api/models/. Lets main.py return a clear 503 instead of a
    500, and keeps every other stage (quality gate, agent, API
    contract) testable before training is done."""

    def __init__(self, stage: str):
        self.stage = stage
        super().__init__(f"{stage} model not trained yet — no weights in apps/api/models/")
