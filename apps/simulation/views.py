from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from .engine import SimulationEngine
from apps.archive.models import SimulationState
# from .tasks import run_simulation_loop # Optional if using celery

def get_engine():
    return SimulationEngine()

@require_POST
def start_simulation(request):
    engine = get_engine()
    state = SimulationState.objects.first()
    if not state:
        state = engine.initialize()
    
    state.is_running = True
    state.save()
    
    # In a real async setup, we'd trigger the loop here.
    # For this demo, we might rely on the client polling /simulation/step/
    # Or trigger a single step and rely on the loop.
    # If I use polling on the frontend to refresh the dashboard, 
    # I can also have a poll to 'advance' the simulation if running?
    # A cleaner way for a simple demo without complex background workers:
    # have the 'status check' endpoint advance the simulation if is_running is True.
    
    # But let's assume I might use a simple task if possible.
    # Or just returning success.
    
    return HttpResponse('<span class="text-green-500">Running</span>')

@require_POST
def pause_simulation(request):
    state = SimulationState.objects.first()
    if state:
        state.is_running = False
        state.save()
    return HttpResponse('<span class="text-yellow-500">Paused</span>')

@require_POST
def reset_simulation(request):
    engine = get_engine()
    engine.initialize()
    return HttpResponse('<span class="text-gray-500">Reset</span>')

def simulation_status(request):
    # This view is polled by HTMX
    state = SimulationState.objects.first()
    if not state:
        engine = get_engine()
        state = engine.initialize()
        
    # LOGIC: If running, advance step!
    # This is a "driver" by inspection pattern (common in simple hacks)
    # If we want it strictly background, we need a worker.
    # I'll enable "drive by poll" for simplicity and robustness without running generic worker.
    if state.is_running:
        engine = get_engine()
        engine.run_step()
        state.refresh_from_db()
        
    # Return fragments or full update?
    # User dashboard has separate text elements: current-year, knowledge-score, etc.
    # HTMX OOB (Out of Band) swaps are great here.
    
    from django.template.loader import render_to_string
    
    # Calculate metrics
    # Knowledge score?
    # Maybe avg semantic score * % preserved?
    # User: "Maximize knowledge preservation value"
    # Metric: Sum of (semantic_score * fidelity_factor) / Total initial value?
    # Fidelity: FULL=1.0, COMPRESSED=0.9, SUMMARIZED=0.5, METADATA=0.1, DELETED=0.0
    
    context = {
        'current_year': state.current_year,
        'knowledge_score': calculate_knowledge_score(),
        'cluster_count': 0, # Placeholder
        'degraded_count': 0, 
    }
    
    # We can return HTML with OOB swaps
    html = f"""
    <span id="current-year" hx-swap-oob="true">{state.current_year}</span>
    <div id="knowledge-score" hx-swap-oob="true">{context['knowledge_score']}%</div>
    """
    return HttpResponse(html)

def calculate_knowledge_score():
    # Mock
    return 85
