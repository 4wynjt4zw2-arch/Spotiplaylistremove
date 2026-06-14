# Quick Start

## Prerequisites

1. **Spotify Developer Account**: Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. **Create an App**: 
   - Click "Create App"
   - Give it a name and description
   - Set Redirect URI to `http://127.0.0.1:8888/callback`
   - Accept terms and click "Save"
3. **Get Credentials**: Copy your **Client ID** and **Client Secret**

## Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

## Configuration

Set your Spotify credentials as environment variables:

**macOS/Linux:**
```bash
export SPOTIFY_CLIENT_ID="your_client_id_here"
export SPOTIFY_CLIENT_SECRET="your_client_secret_here"
```

**Windows (PowerShell):**
```powershell
$env:SPOTIFY_CLIENT_ID="your_client_id_here"
$env:SPOTIFY_CLIENT_SECRET="your_client_secret_here"
```

**Windows (CMD):**
```cmd
set SPOTIFY_CLIENT_ID=your_client_id_here
set SPOTIFY_CLIENT_SECRET=your_client_secret_here
```

## Usage

```bash
python remove_rap.py
```

1. The script will open a browser window for Spotify authentication
2. Authorize the app when prompted
3. Review the list of detected rap/hip-hop tracks
4. Type **`DELETE`** (all caps) and press Enter to confirm removal
5. Any other input will abort the operation

## Safety Features

- ✅ **Dry-run by default**: Shows all tracks before any deletion
- ✅ **Explicit confirmation**: Requires typing "DELETE" to proceed
- ✅ **Rate limit handling**: Automatically retries on API limits
- ✅ **Error recovery**: Handles network issues and transient failures

## Customization

Edit `RAP_KEYWORDS` in `remove_rap.py` to customize genre detection:

```python
RAP_KEYWORDS: tuple[str, ...] = (
    "rap",
    "hip hop",
    "hip-hop",
    # Add your own keywords here
)
```

Optional environment variables:
- `SPOTIFY_REDIRECT_URI`: Override default redirect URI
- `SPOTIFY_CACHE_PATH`: Customize token cache location
