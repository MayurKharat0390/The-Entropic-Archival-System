import json
import numpy as np
from sklearn.cluster import HDBSCAN
from apps.archive.models import DataItem, KnowledgeCluster
# import hdbscan # If standalone, but sk-learn 1.3 has it.

class ClusterManager:
    def recluster_all(self):
        # 1. Get embeddings for all items
        items = DataItem.objects.exclude(degradation_stage='DELETED').exclude(embedding__isnull=True)
        if not items.exists():
            return

        embeddings_list = []
        valid_items = []
        for item in items:
            if item.embedding:
                try:
                    emb = json.loads(item.embedding)
                    embeddings_list.append(emb)
                    valid_items.append(item)
                except:
                    continue
        
        if not embeddings_list:
            return

        embeddings = np.array(embeddings_list)
        
        # 2. Apply HDBSCAN clustering
        # min_cluster_size needs to be <= n_samples
        min_size = min(3, len(embeddings))
        if len(embeddings) < 2:
            return

        clusterer = HDBSCAN(min_cluster_size=min_size)
        clusters = clusterer.fit_predict(embeddings)
        
        # 3. Create/update clusters
        # Reset existing cluster assignments? 
        # Or update.
        # Ideally we might clear old clusters if re-clustering from scratch.
        
        unique_labels = set(clusters)
        
        for cluster_id in unique_labels:
            if cluster_id != -1:  # -1 = noise
                self.update_cluster(cluster_id, embeddings, clusters, valid_items)

    def update_cluster(self, cluster_id, embeddings, labels, items):
        # Find items in this cluster
        # items is a list of DataItem objects corresponding to embeddings/labels indices
        
        item_indices = [i for i, c in enumerate(labels) if c == cluster_id]
        cluster_items = [items[i] for i in item_indices]
        
        if not cluster_items:
            return

        # Calculate centroid
        cluster_embeddings = [embeddings[i] for i in item_indices]
        centroid = np.mean(cluster_embeddings, axis=0)
        
        # Find best representative (highest semantic score)
        # We need to sort cluster_items by semantic_score
        cluster_items.sort(key=lambda x: x.semantic_score, reverse=True)
        representative = cluster_items[0]
        
        # Update cluster
        # cluster_id from HDBSCAN is transient (0, 1, 2...). 
        # We should create a new KnowledgeCluster or map to existing?
        # For simplicity, we create new ones or update if we track them.
        # But here identifiers might change.
        # Let's assume we create a new set of clusters each recluster or try to match centroid?
        # User code: KnowledgeCluster.objects.update_or_create(id=cluster_id ...)
        # Using DB ID as HDBSCAN ID is risky if ID conflicts or persistence issues.
        # But for simulation, maybe okay.
        # Better: use name or specific field.
        # I will use `name=f"Cluster {cluster_id}"` and create fresh if needed, 
        # but `update_or_create(id=...)` implies forcing ID.
        # Since DB IDs auto-increment, forcing specific small IDs might conflict if we deleted others?
        # Actually standard auto-increment starts at 1. HDBSCAN starts at 0.
        # I'll simply create new ones and assign them.
        
        # Strategy:
        # Wipe all clusters?
        # Or smarter update.
        # Simple: Create new Cluster object.
        
        cluster, created = KnowledgeCluster.objects.get_or_create(
            name=f"Cluster {cluster_id}_{representative.id}" # Unique name
        )
        
        cluster.centroid_embedding = json.dumps(centroid.tolist())
        cluster.topic_keywords = self.extract_keywords(cluster_items)
        cluster.save()
        
        # Update items
        for item in cluster_items:
            item.cluster = cluster
            item.is_cluster_representative = (item == representative)
            item.save()

    def extract_keywords(self, items):
        # Mock keyword extraction
        # Real: TF-IDF or similar
        words = []
        for item in items[:5]: # Top 5
            words.extend(item.title.split())
        
        # Return top 5 frequent words
        from collections import Counter
        counts = Counter(words)
        return [w for w, c in counts.most_common(5) if len(w) > 3]

    def get_all_embeddings(self):
        # Helper not strictly used if logic is inline
        pass
