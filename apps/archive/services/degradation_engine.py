import os
from django.conf import settings
from PIL import Image
import gzip
import shutil

class DegradationEngine:
    STAGES = ['FULL', 'COMPRESSED', 'SUMMARIZED', 'METADATA', 'DELETED']
    
    def degrade_item(self, item, target_stage):
        try:
            current_index = self.STAGES.index(item.degradation_stage)
            target_index = self.STAGES.index(target_stage)
        except ValueError:
            return # Invalid stage
        
        if current_index >= target_index:
            return # Already degraded

        # Apply transformations sequentially
        for i in range(current_index, target_index):
            transition = f"{self.STAGES[i]}_TO_{self.STAGES[i+1]}"
            self.apply_transition(item, transition)
        
        item.degradation_stage = target_stage
        item.save()
    
    def apply_transition(self, item, transition):
        if transition == 'FULL_TO_COMPRESSED':
            self.compress_file(item)
        elif transition == 'COMPRESSED_TO_SUMMARIZED':
            self.summarize_content(item)
        elif transition == 'SUMMARIZED_TO_METADATA':
            self.extract_metadata_only(item)
        elif transition == 'METADATA_TO_DELETED':
            self.delete_completely(item)
            
    def compress_file(self, item):
        # Apply compression based on content type
        if not item.current_file:
            # If no current file, maybe assume original is current
            if item.original_file:
                # Copy original to current first if not present
                # But typically current_file should match degradation stage
                pass
        
        # Determine source file
        source_field = item.current_file if item.current_file else item.original_file
        if not source_field:
            return

        source_path = source_field.path
        if not os.path.exists(source_path):
            return

        # Prepare dest path
        filename = os.path.basename(source_path)
        dest_dir = os.path.join(settings.MEDIA_ROOT, 'compressed')
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)
        dest_path = os.path.join(dest_dir, filename)

        # Logic
        if item.content_type.startswith('image'):
            try:
                with Image.open(source_path) as img:
                    img.save(dest_path, optimize=True, quality=85)
                # Update item
                item.current_file.name = f"media/compressed/{filename}"
                item.current_size = os.path.getsize(dest_path)
            except Exception as e:
                print(f"Error compressing image: {e}")
                # Fallback to copy
                shutil.copy2(source_path, dest_path)
                item.current_file.name = f"media/compressed/{filename}"
                item.current_size = os.path.getsize(dest_path)
        else:
            # Gzip for text/others
            try:
                with open(source_path, 'rb') as f_in:
                    with gzip.open(dest_path + '.gz', 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                item.current_file.name = f"media/compressed/{filename}.gz"
                item.current_size = os.path.getsize(dest_path + '.gz')
            except Exception as e:
                print(f"Error compressing file: {e}")

    def summarize_content(self, item):
        # Generate semantic summary
        # For now, placeholder or basic text extraction
        # Assuming we keep the summary in item.summary and maybe delete the file or keep it?
        # "SUMMARIZED" stage implies we rely on summary.
        # Ideally, we replace content with a text file containing summary.
        # Or just store in DB.
        
        # Mock summary
        item.summary = f"Summary of {item.title}: This content has been summarized to save space."
        # Reduce size significantly
        item.current_size = len(item.summary)
        # Maybe remove the compressed file to save space?
        # "SUMMARIZED" usually implies file is gone or replaced by summary file.
        # User model has `current_file`.
        # I will remove `current_file` to save space or point it to a small text file.
        if item.current_file:
            # Delete physical file?
            # item.current_file.delete(save=False) # Django delete
            pass
        item.current_file = None 
        # But we need to update size.

    def extract_metadata_only(self, item):
        # Delete content, keep metadata only
        item.summary = None # Remove summary too if going to metadata only?
        item.current_file = None
        item.current_size = len(str(item.metadata)) # Estimating size

    def delete_completely(self, item):
        # Permanent deletion
        item.current_file = None
        item.original_file = None # Should we delete original?
        # "DELETED" stage -> "Permanently Deleted".
        # Maybe keep record but 0 storage.
        item.current_size = 0
        # Ideally we might delete the record or keep it as a tombstone.
        # Keeping as tombstone (stage=DELETED).
