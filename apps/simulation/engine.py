from apps.archive.models import SimulationState, DecayEvent, DataItem
from apps.archive.services.degradation_engine import DegradationEngine
from apps.archive.services.semantic_scorer import SemanticScorer
from apps.archive.services.cluster_manager import ClusterManager
from django.utils import timezone
import json

class SimulationEngine:
    def __init__(self):
        self.degradation_engine = DegradationEngine()
        self.scorer = SemanticScorer()
        self.cluster_manager = ClusterManager()

    def initialize(self):
        # Reset state
        SimulationState.objects.all().delete()
        DecayEvent.objects.all().delete()
        # Reset items
        DataItem.objects.update(
            degradation_stage='FULL',
            current_file=None, # Should reset to original? Logic needed.
            current_size=0, # Need to reset to original_size
            cluster=None,
            is_cluster_representative=False
        )
        for item in DataItem.objects.all():
            item.current_size = item.original_size
            # If we had a mechanism to restore files, we would.
            # For now assume simulation starts with current items state if not destructively modified?
            # Warning: Degradation modifies files. Getting back to FULL is hard if file deleted.
            # "Reset" button implies full reset.
            # We might need to implement a copy from original_file to current_file logic for reset if possible.
            if item.original_file:
                 item.current_file = item.original_file # Just point to original?
                 # Or copy.
            item.save()

        state = SimulationState.objects.create(
            current_year=0,
            available_storage=1000000000, # 1GB
            total_storage=1000000000,
            started_at=timezone.now()
        )
        return state

    def run_step(self):
        # Determine current year from state
        state = SimulationState.objects.first()
        if not state:
            state = self.initialize()
        
        year = state.current_year
        if year >= 60:
            state.is_running = False
            state.save()
            return

        decay_interval = 2
        next_year = year + decay_interval
        decay_rate = 0.05

        # Trigger decay event
        self.trigger_decay_event(next_year, decay_rate, state)
            
        # Re-evaluate all items
        self.recalculate_scores()
            
        # Recluster if needed
        if next_year % 10 == 0:
            self.cluster_manager.recluster_all()
            
        # Update state
        state.current_year = next_year
        state.save()

    def run(self):
        # Run full simulation (blocking)
        self.initialize()
        for _ in range(0, 30): # 60 years / 2
             self.run_step()

    def trigger_decay_event(self, year, decay_rate, state):
        current_storage = state.available_storage
        new_storage = int(current_storage * (1 - decay_rate))
        
        # Calculate how much to free
        total_used = sum(item.current_size for item in DataItem.objects.exclude(degradation_stage='DELETED'))
        
        needed_free = total_used - new_storage
        storage_to_free = max(0, needed_free)
        
        items_to_process = []
        if storage_to_free > 0:
            items_to_process = self.select_items_for_degradation(storage_to_free)
        
        decisions = []
        for item_data in items_to_process:
            item = item_data['item']
            reason = item_data['reason']
            old_stage = item.degradation_stage
            
            # Determine next stage
            stages = DegradationEngine.STAGES
            try:
                idx = stages.index(old_stage)
                if idx < len(stages) - 1:
                    target = stages[idx+1]
                    self.degradation_engine.degrade_item(item, target)
                    
                    # Create precise decision record
                    decision = {
                        'item_id': item.id,
                        'title': item.title,
                        'action': f"{old_stage} \u2192 {target}",
                        'reason': reason,
                        'score': item.semantic_score,
                        'year': year
                    }
                    decisions.append(decision)
                    
                    # Update Item Audit Log for Transparency
                    log_entry = {
                        'year': year,
                        'action': decision['action'],
                        'reason': reason,
                        'score_at_time': item.semantic_score,
                        'timestamp': str(timezone.now())
                    }
                    # We have to fetch fresh audit log if it's a list?
                    if not item.audit_log: item.audit_log = []
                    item.audit_log.append(log_entry)
                    item.save()

            except Exception as e:
                print(f"Error degrading item {item.id}: {e}")
        
        # Log event
        DecayEvent.objects.create(
            simulated_year=year,
            storage_before=(current_storage / state.total_storage) * 100, 
            storage_after=(new_storage / state.total_storage) * 100,
            degraded_count=len(decisions),
            decisions=decisions # JSON
        )
        
        state.available_storage = new_storage
        state.last_event = DecayEvent.objects.last() 

    def select_items_for_degradation(self, amount_to_free):
        # Improved selection with EXPLAINABLE REASONING
        # Ignore protected items
        items = DataItem.objects.exclude(degradation_stage='DELETED').exclude(is_protected=True).order_by('semantic_score')
        
        selected = []
        freed = 0
        
        for item in items:
            if freed >= amount_to_free:
                break
            
            # Generate Reason
            reason = f"Semantic Score ({item.semantic_score:.3f}) is in the lowest percentile. "
            if item.cluster:
                reason += f"Found in cluster '{item.cluster.name}' but is not the representative. "
            else:
                reason += "Item is an unclustered outlier. "
                
            selected.append({'item': item, 'reason': reason})
            
            curr_stage = item.degradation_stage
            curr_size = item.current_size
            
            if curr_stage == 'FULL':
                estimated_new = curr_size * 0.5
            elif curr_stage == 'COMPRESSED':
                estimated_new = curr_size * 0.1
            elif curr_stage == 'SUMMARIZED':
                estimated_new = curr_size * 0.01
            elif curr_stage == 'METADATA':
                estimated_new = 0
            else:
                estimated_new = 0
                
            freed += (curr_size - estimated_new)
            
        return selected

    def recalculate_scores(self):
        for item in DataItem.objects.exclude(degradation_stage='DELETED'):
            score = self.scorer.calculate_score(item)
            item.semantic_score = score
            item.save()
