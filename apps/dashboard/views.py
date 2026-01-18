from django.shortcuts import render, get_object_or_404, redirect
from apps.archive.models import DataItem, SimulationState, KnowledgeCluster, DecayEvent
from apps.archive.services.metrics import MetricsCalculator
import json

def index(request):
    state = SimulationState.objects.first()
    recent_events = DecayEvent.objects.order_by('-timestamp')[:5]
    comparison_data = MetricsCalculator().compare_strategies()
    
    context = {
        'state': state,
        'recent_events': recent_events,
        'current_year': state.current_year if state else 0,
        'knowledge_score': 100,
        'cluster_count': KnowledgeCluster.objects.count(),
        'degraded_count': DataItem.objects.exclude(degradation_stage='FULL').count(),
        'comparison_data': json.dumps(comparison_data)
    }
    return render(request, 'dashboard/index.html', context)

def query(request):
    query = request.GET.get('q', '')
    results = []
    if query:
        results = DataItem.objects.filter(title__icontains=query) | DataItem.objects.filter(metadata__icontains=query)
        results = results.exclude(degradation_stage='DELETED')[:20]
    
    if request.headers.get('HX-Request'):
        return render(request, 'dashboard/partials/search_results.html', {'results': results})
        
    return render(request, 'dashboard/query.html', {'results': results})

def item_detail(request, pk):
    item = get_object_or_404(DataItem, pk=pk)
    return render(request, 'dashboard/item_detail.html', {'item': item})

def item_toggle_lock(request, pk):
    item = get_object_or_404(DataItem, pk=pk)
    item.is_protected = not item.is_protected
    item.save()
    return redirect('item_detail', pk=pk)

def clusters(request):
    clusters_list = KnowledgeCluster.objects.all()
    return render(request, 'dashboard/clusters.html', {'clusters': clusters_list})
    clusters_list = KnowledgeCluster.objects.all()
    return render(request, 'dashboard/clusters.html', {'clusters': clusters_list})
