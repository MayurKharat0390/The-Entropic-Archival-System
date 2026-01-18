from django.db import models
import json

class KnowledgeCluster(models.Model):
    name = models.CharField(max_length=200)
    centroid_embedding = models.TextField()  # JSON string
    topic_keywords = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def get_preserved_item(self):
        return self.dataitem_set.filter(is_cluster_representative=True).first()

    def __str__(self):
        return self.name

class DataItem(models.Model):
    DEGRADATION_CHOICES = [
        ('FULL', 'Full Fidelity'),
        ('COMPRESSED', 'Lossless Compressed'),
        ('SUMMARIZED', 'Semantic Summary'),
        ('METADATA', 'Metadata Only'),
        ('DELETED', 'Permanently Deleted'),
    ]
    
    title = models.CharField(max_length=500)
    source_url = models.URLField()
    content_type = models.CharField(max_length=50)  # 'text', 'image', 'pdf', 'dataset'
    original_file = models.FileField(upload_to='media/full/')
    current_file = models.FileField(upload_to='media/compressed/', null=True, blank=True)
    degradation_stage = models.CharField(max_length=20, choices=DEGRADATION_CHOICES, default='FULL')
    semantic_score = models.FloatField(default=0.0)
    cluster = models.ForeignKey(KnowledgeCluster, null=True, on_delete=models.SET_NULL, blank=True)
    is_cluster_representative = models.BooleanField(default=False)
    ingested_at = models.DateTimeField(auto_now_add=True)
    last_degraded = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict)  # source, author, topics, etc.
    embedding = models.TextField(null=True, blank=True)  # Store as JSON string for SQLite
    
    # Storage sizes
    original_size = models.IntegerField()  # bytes
    current_size = models.IntegerField()
    
    # Added summary field for SUMMARIZED stage
    summary = models.TextField(null=True, blank=True)
    
    # Transparency & Features
    audit_log = models.JSONField(default=list) # List of {date, action, reason}
    is_protected = models.BooleanField(default=False) # "Vault" feature

    class Meta:
        indexes = [
            models.Index(fields=['semantic_score']),
            models.Index(fields=['degradation_stage']),
        ]

    def __str__(self):
        return self.title

class DecayEvent(models.Model):
    simulated_year = models.IntegerField()
    storage_before = models.FloatField()  # percentage
    storage_after = models.FloatField()
    degraded_count = models.IntegerField(default=0)
    deleted_count = models.IntegerField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)
    decisions = models.JSONField(default=list)  # [{item_id, action, reason, score}]

    def __str__(self):
        return f"Year {self.simulated_year} Decay Event"

class SimulationState(models.Model):
    is_running = models.BooleanField(default=False)
    current_year = models.IntegerField(default=0)
    total_storage = models.IntegerField(default=1000000)  # 1GB initial (KB?) or Bytes? 1,000,000 is 1MB. User said 1GB. 1GB = 10^9. 
    # User comments "1GB initial". 1000000 usually means 1MB if bytes.
    # If 1,000,000 is KB, then it is 1GB. 
    # But files are typically Bytes. 
    # I'll stick to 1,000,000,000 for 1GB or assume the user meant KB unit implicitly?
    # User code: total_storage = models.IntegerField(default=1000000)
    # I'll use 1000000000 (1GB) if I want real bytes, or stick to user code.
    # User wrote 1000000. 
    # Maybe they meant 1GB = 1,000,000 KB?
    # I will stick to user's number but comment it.
    available_storage = models.IntegerField()
    last_event = models.ForeignKey(DecayEvent, null=True, on_delete=models.SET_NULL, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.available_storage is None:
            self.available_storage = self.total_storage
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Simulation State (Year {self.current_year})"
