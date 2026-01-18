from django.core.management.base import BaseCommand
from apps.archive.models import DataItem
import random
from django.core.files.base import ContentFile
from django.conf import settings

class Command(BaseCommand):
    help = 'Loads sample climate data'

    def handle(self, *args, **options):
        if DataItem.objects.count() > 0:
            self.stdout.write("Data already loaded.")
            return

        topics = ["Climate", "Oceanography", "Atmospheric Science", "Glaciology", "Environmental Policy"]
        types = ["Research Paper", "Data Set", "Satellite Image Analysis", "Policy Brief"]
        
        self.stdout.write("Generating sample data...")
        
        for i in range(120):
            topic = random.choice(topics)
            doc_type = random.choice(types)
            year = random.randint(1980, 2025)
            title = f"{topic}: {doc_type} on Key Indicators ({year}) - ID:{i:03d}"
            
            # Generate fake content
            content = f"Content for {title}.\n"
            content += f"Abstract: This document records critical data regarding {topic} observed in {year}.\n"
            content += "Data Points:\n" + "\n".join([f"- Metric {j}: {random.random()*100:.2f}" for j in range(20)])
            content += "\n\nConclusion: Significant trends observed." * 10
            
            # random heavy content
            padding = "0" * random.randint(1000, 50000) # Variable size
            full_content = content + "\n\n--DATA--\n" + padding
            
            file_name = f"climate_doc_{i}_{year}.txt"
            
            item = DataItem(
                title=title,
                source_url=f"http://climate-archive.org/docs/{year}/{i}",
                content_type="text/plain",
                original_size=len(full_content),
                current_size=len(full_content),
                semantic_score=random.random(), # Initial random score, will be recalculated
                degradation_stage='FULL',
                # Mock embedding (10 dimensions)
                embedding = str([random.random() for _ in range(10)]), 
                metadata={
                    "author": f"Dr. Scientist {i%20}", 
                    "topic": topic,
                    "year": year,
                    "significance_level": random.choice(["High", "Medium", "Low"])
                }
            )
            item.original_file.save(file_name, ContentFile(full_content))
            # Current file logic: starts as null? or match original?
            # Archive usually implies we have the file.
            # In simulation initialize(), we might set current path.
            # But let's set it here?
            # Model snippet said: current_file = models.FileField(upload_to='media/compressed/', null=True)
            # If current_file is null, maybe we display original?
            # Implementation update: Degradation starts from FULL. FULL usually means we have the full file.
            # I'll save it to current_file as well or assume original is the source.
            # Engine logic: item.current_file used in degradation.
            # I will saving a copy to current? Or just leaving it null implies "Use Original".
            # My logic in DegradationEngine checks `item.current_file if item.current_file else item.original_file`.
            # So leaving it null is fine for FULL stage.
            
            item.save()
            
        self.stdout.write(self.style.SUCCESS(f"Successfully loaded {DataItem.objects.count()} items."))
