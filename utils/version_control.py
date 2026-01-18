"""
Version Control System for Training Videos

This module manages version tracking for training videos, detecting changes
in source documents and automatically creating new versions when needed.
"""

import json
import os
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Version control database path
VERSION_DB_PATH = "data/version_control.json"
VERSIONS_DIR = "data/versions"


class VersionControl:
    """Manages version control for training videos."""
    
    def __init__(self, db_path: str = VERSION_DB_PATH):
        self.db_path = db_path
        self.versions_dir = VERSIONS_DIR
        
        # Ensure directories exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        os.makedirs(self.versions_dir, exist_ok=True)
        
        # Load existing database
        self.db = self._load_database()
    
    def _load_database(self) -> Dict:
        """Load version control database from JSON file."""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading version database: {e}")
                return {}
        return {}
    
    def _save_database(self):
        """Save version control database to JSON file."""
        try:
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self.db, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving version database: {e}")
    
    def _calculate_file_hash(self, file_path: str) -> Optional[str]:
        """Calculate SHA-256 hash of a file."""
        if not os.path.exists(file_path):
            return None
        
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating file hash: {e}")
            return None
    
    def _calculate_content_hash(self, content: str) -> str:
        """Calculate SHA-256 hash of text content."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def get_video_id(self, service_name: str) -> str:
        """Generate a unique video ID from service name."""
        safe_name = service_name.replace(" ", "_").replace("/", "_").replace("\\", "_")
        return f"video_{safe_name}"
    
    def check_source_changed(
        self, 
        video_id: str, 
        source_path: Optional[str] = None,
        source_content: Optional[str] = None
    ) -> Tuple[bool, Optional[str], Optional[int]]:
        """
        Check if source document has changed.
        
        Returns:
            (has_changed, current_hash, latest_version)
        """
        if video_id not in self.db:
            return (True, None, 0)
        
        video_data = self.db[video_id]
        latest_version = self.get_latest_version(video_id)
        
        if latest_version is None:
            return (True, None, 0)
        
        latest_version_data = video_data["versions"][str(latest_version)]
        previous_hash = latest_version_data.get("source_hash")
        
        # Calculate current hash
        current_hash = None
        if source_path and os.path.exists(source_path):
            current_hash = self._calculate_file_hash(source_path)
        elif source_content:
            current_hash = self._calculate_content_hash(source_content)
        
        if current_hash is None:
            return (True, None, latest_version)
        
        # Check if hash changed
        has_changed = previous_hash != current_hash
        
        return (has_changed, current_hash, latest_version)
    
    def get_latest_version(self, video_id: str) -> Optional[int]:
        """Get the latest version number for a video."""
        if video_id not in self.db:
            return None
        
        versions = self.db[video_id].get("versions", {})
        if not versions:
            return None
        
        version_numbers = [int(v) for v in versions.keys()]
        return max(version_numbers) if version_numbers else None
    
    def create_new_version(
        self,
        video_id: str,
        video_path: str,
        service_name: str,
        source_path: Optional[str] = None,
        source_content: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Create a new version entry for a video.
        
        Args:
            video_id: Unique identifier for the video
            video_path: Path to the video file
            service_name: Name of the service/training
            source_path: Path to source PDF/document
            source_content: Source content as string
            metadata: Additional metadata (voice, slides count, etc.)
        
        Returns:
            Version information dictionary
        """
        # Check if source changed
        has_changed, current_hash, latest_version = self.check_source_changed(
            video_id, source_path, source_content
        )
        
        # Determine new version number
        if has_changed or latest_version is None:
            new_version = (latest_version or 0) + 1
        else:
            # Source hasn't changed, but creating new version anyway
            new_version = (latest_version or 0) + 1
        
        # Calculate source hash if not already calculated
        if current_hash is None:
            if source_path and os.path.exists(source_path):
                current_hash = self._calculate_file_hash(source_path)
            elif source_content:
                current_hash = self._calculate_content_hash(source_content)
        
        # Create version entry
        version_entry = {
            "version": new_version,
            "created_at": datetime.now().isoformat(),
            "video_path": video_path,
            "source_path": source_path,
            "source_hash": current_hash,
            "metadata": metadata or {}
        }
        
        # Initialize video entry if doesn't exist
        if video_id not in self.db:
            self.db[video_id] = {
                "video_id": video_id,
                "service_name": service_name,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "versions": {}
            }
        
        # Add version
        self.db[video_id]["versions"][str(new_version)] = version_entry
        self.db[video_id]["updated_at"] = datetime.now().isoformat()
        
        # Save database
        self._save_database()
        
        logger.info(f"Created version {new_version} for video {video_id}")
        
        return {
            "version": new_version,
            "video_id": video_id,
            "service_name": service_name,
            "created_at": version_entry["created_at"],
            "video_path": video_path,
            "source_changed": has_changed
        }
    
    def get_version_history(self, video_id: str) -> List[Dict]:
        """Get complete version history for a video."""
        if video_id not in self.db:
            return []
        
        versions = self.db[video_id].get("versions", {})
        
        # Convert to list and sort by version number
        version_list = []
        for version_num, version_data in versions.items():
            version_list.append({
                "version": int(version_num),
                **version_data
            })
        
        # Sort by version number (descending - newest first)
        version_list.sort(key=lambda x: x["version"], reverse=True)
        
        return version_list
    
    def get_all_videos(self) -> List[Dict]:
        """Get summary of all videos with their latest versions."""
        videos = []
        for video_id, video_data in self.db.items():
            latest_version = self.get_latest_version(video_id)
            latest_version_data = None
            if latest_version:
                latest_version_data = video_data["versions"].get(str(latest_version), {})
            
            videos.append({
                "video_id": video_id,
                "service_name": video_data.get("service_name", video_id),
                "created_at": video_data.get("created_at"),
                "updated_at": video_data.get("updated_at"),
                "latest_version": latest_version,
                "total_versions": len(video_data.get("versions", {})),
                "latest_video_path": latest_version_data.get("video_path") if latest_version_data else None
            })
        
        # Sort by updated_at (most recent first)
        videos.sort(key=lambda x: x.get("updated_at") or "", reverse=True)
        return videos
    
    def get_version_info(self, video_id: str, version: int) -> Optional[Dict]:
        """Get specific version information."""
        if video_id not in self.db:
            return None
        
        version_data = self.db[video_id]["versions"].get(str(version))
        if not version_data:
            return None
        
        return {
            "version": version,
            "video_id": video_id,
            "service_name": self.db[video_id].get("service_name"),
            **version_data
        }
    
    def delete_version(self, video_id: str, version: int) -> bool:
        """Delete a specific version (keeps the video file)."""
        if video_id not in self.db:
            return False
        
        if str(version) not in self.db[video_id]["versions"]:
            return False
        
        del self.db[video_id]["versions"][str(version)]
        self._save_database()
        
        logger.info(f"Deleted version {version} for video {video_id}")
        return True


# Global instance
_version_control = None

def get_version_control() -> VersionControl:
    """Get global version control instance."""
    global _version_control
    if _version_control is None:
        _version_control = VersionControl()
    return _version_control
