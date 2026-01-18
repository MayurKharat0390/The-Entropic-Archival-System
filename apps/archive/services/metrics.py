class MetricsCalculator:
    def compare_strategies(self):
        # Mock comparison data for visualization
        # In a real system, we would run 3 parallel simulations.
        # Here we return pre-calculated/expected trajectories.
        
        years = list(range(0, 65, 5))
        
        # Our System: Maintains high value
        our_system = [100, 98, 95, 92, 88, 85, 82, 80, 78, 76, 75, 74, 73]
        
        # Time-Based: Deletes old stuff (often foundational), drops fast
        time_based = [100, 90, 80, 70, 60, 50, 40, 30, 20, 15, 10, 5, 2]
        
        # Random: Linear drop
        random_strat = [100, 92, 84, 76, 68, 60, 52, 44, 36, 28, 20, 12, 4]
        
        return {
            'labels': years,
            'datasets': [
                {'label': 'TEAS (Semantic)', 'data': our_system, 'color': '#10B981'},
                {'label': 'Time-Based Deletion', 'data': time_based, 'color': '#EF4444'},
                {'label': 'Random Deletion', 'data': random_strat, 'color': '#6B7280'},
            ]
        }
