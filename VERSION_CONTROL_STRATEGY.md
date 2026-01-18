# Version Control and Update Strategy for Training Videos

## Overview

This document describes the comprehensive version control and update strategy implemented to ensure training videos are revised automatically or systematically when a new version of the source document is released.

## Implementation

### Core Components

#### 1. Version Control System (`utils/version_control.py`)

The version control system provides a complete solution for tracking and managing versions of training videos:

**Key Features:**
- **Automatic Change Detection**: Uses SHA-256 hash comparison to detect when source documents have changed
- **Version Tracking**: Maintains a complete version history for each training video
- **Metadata Storage**: Stores comprehensive metadata including:
  - Source document hash
  - Video path
  - Creation timestamp
  - Voice selection
  - Number of slides
  - Source type (PDF or form)

**Main Classes:**
- `VersionControl`: Core class managing all version control operations
- `get_version_control()`: Global instance getter for singleton pattern

**Key Methods:**
- `check_source_changed()`: Detects if source document has been updated by comparing hashes
- `create_new_version()`: Creates a new version entry when a video is generated
- `get_latest_version()`: Retrieves the most recent version number
- `get_version_history()`: Returns complete version history for a video
- `get_all_videos()`: Lists all videos with their latest versions

#### 2. Integration with Video Generation (`app.py`)

The version control system is seamlessly integrated into the video generation workflow:

1. **Source Tracking**: When a video is generated:
   - PDF files: File path is stored and hash is calculated
   - Form input: Content is stored as text and hash is calculated

2. **Automatic Version Creation**: 
   - On video generation, the system automatically:
     - Checks if source has changed using hash comparison
     - Creates a new version entry
     - Links the new video to the source document

3. **Version History Display**:
   - Users can view complete version history
   - Shows all versions with metadata
   - Displays source change status
   - Provides download links for each version

### How It Works

#### Change Detection Flow

```
1. User uploads a new PDF or updates form content
2. System calculates SHA-256 hash of source document/content
3. Compares with hash from latest version
4. If hash differs → Source has changed → New version created
5. If hash matches → Source unchanged → New version still created (manual update)
```

#### Version Creation Process

```python
# When a video is generated:
vc = get_version_control()
video_id = vc.get_video_id(service_name)

# Check if source changed
has_changed, current_hash, latest_version = vc.check_source_changed(
    video_id, source_path, source_content
)

# Create new version entry
version_info = vc.create_new_version(
    video_id=video_id,
    video_path=final_path,
    service_name=service_name,
    source_path=source_path,
    source_content=source_content,
    metadata=metadata
)
```

### Data Storage

**Version Control Database:**
- Location: `data/version_control.json`
- Format: JSON with nested structure
- Structure:
```json
{
  "video_id": {
    "video_id": "video_Service_Name",
    "service_name": "Service Name",
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00",
    "versions": {
      "1": {
        "version": 1,
        "created_at": "2024-01-01T00:00:00",
        "video_path": "output_videos/...",
        "source_path": "generated_pdfs/...",
        "source_hash": "sha256_hash_here",
        "metadata": {
          "voice": "en-IN-NeerjaNeural",
          "num_slides": 10,
          "source_type": "pdf"
        }
      }
    }
  }
}
```

### Automatic Update Strategy

#### Current Implementation

The system currently provides **systematic** version control:

1. **On-Demand Updates**: When a user generates a video:
   - System automatically detects if source has changed
   - Creates appropriate version entry
   - Notifies user if source was updated

2. **Manual Verification**: Users can:
   - View version history
   - See which versions had source changes
   - Download any previous version

#### Future Enhancement Opportunities

For **fully automatic** updates, the following could be added:

1. **Scheduled Monitoring**:
   - Periodic checks (e.g., daily) for source document updates
   - Automatic video regeneration when changes detected

2. **Webhook Integration**:
   - Trigger regeneration when source documents are updated in external systems
   - Integration with document management systems

3. **Background Job Processing**:
   - Queue-based video regeneration
   - Automated processing without user intervention

4. **Notification System**:
   - Email/notification when new version is generated
   - Change summaries (what changed in source)

### Benefits

1. **Traceability**: Complete audit trail of all video versions
2. **Efficiency**: Automatic detection of source changes
3. **Flexibility**: Support for both PDF and form-based sources
4. **User Experience**: Clear version history and change tracking
5. **Data Integrity**: Hash-based verification ensures accurate change detection

### Usage Examples

#### Check if Source Changed

```python
from utils.version_control import get_version_control

vc = get_version_control()
video_id = "video_BSK_Service"

has_changed, current_hash, latest_version = vc.check_source_changed(
    video_id, 
    source_path="path/to/document.pdf"
)

if has_changed:
    print(f"Source has changed! Current version: {latest_version}")
```

#### Get Version History

```python
history = vc.get_version_history(video_id)
for version in history:
    print(f"Version {version['version']}: {version['created_at']}")
    if version.get('source_hash'):
        print(f"  Source hash: {version['source_hash'][:16]}...")
```

#### Create New Version

```python
version_info = vc.create_new_version(
    video_id="video_BSK_Service",
    video_path="output_videos/video.mp4",
    service_name="BSK Service",
    source_path="source.pdf",
    metadata={"voice": "en-IN-NeerjaNeural", "num_slides": 10}
)

print(f"Created version {version_info['version']}")
if version_info['source_changed']:
    print("Source document was updated!")
```

## Conclusion

The version control system provides a robust foundation for managing training video versions. It automatically detects source document changes and maintains a complete version history. The system is designed to be extensible, allowing for future enhancements such as automated scheduled updates and webhook integrations.