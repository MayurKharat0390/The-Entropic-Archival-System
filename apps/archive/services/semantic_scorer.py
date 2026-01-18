import random

class SemanticScorer:
    def calculate_score(self, item):
        # Dimension 1: Historical Significance (0-1)
        significance = self.calc_historical_significance(item)
        
        # Dimension 2: Reconstructability (0-1, lower = more unique)
        reconstructability = self.calc_reconstructability(item)
        
        # Dimension 3: Interdisciplinary Relevance (0-1)
        relevance = self.calc_interdisciplinary_relevance(item)
        
        # Weighted formula (adjustable)
        final_score = (
            0.5 * significance +
            0.3 * (1 - reconstructability) +  # Invert: low reconstructability = higher score
            0.2 * relevance
        )
        return round(final_score, 3)

    def calc_historical_significance(self, item):
        # Mock implementation: longer title or earlier ingestion might mean more significance
        # For now, random with seed based on ID to be deterministic-ish
        random.seed(item.id)
        return random.random()

    def calc_reconstructability(self, item):
        # Mock: 0.0 to 1.0
        random.seed(item.id + 1)
        return random.random()

    def calc_interdisciplinary_relevance(self, item):
        # Mock
        random.seed(item.id + 2)
        return random.random()
