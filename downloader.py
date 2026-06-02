import os
import sys
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote

TARGET_URL = "https://files.hybridized.org/sets/hybrid/Hybrid%20-%20Burning%20Man%202004%20%282004-09-02%29/"
DOWNLOAD_DIR = "downloads"

def format_size(size):
    size_mb = size / (1024.0 * 1024.0)
    return f"{size_mb:.1f} MB"

def download_file(session, url, local_path):
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    
    try:
        response = session.get(url, stream=True, timeout=10)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        size_str = format_size(total_size) if total_size else "Unknown size"
        
        print(f"File: {unquote(url.split('/')[-1])} | Size: {size_str}")
        
        downloaded = 0
        with open(local_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size:
                        percent = int((downloaded / total_size) * 100)
                        # Print progress on the same line
                        sys.stdout.write(f"\rProgress: [{percent:3d}%]")
                        sys.stdout.flush()
        
        if total_size:
            print() # Move to next line after progress is complete
            
    except Exception as e:
        print(f"\nError downloading {url}: {e}")

def crawl_and_download(url, base_url, base_dir, session):
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"Error fetching directory {url}: {e}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')
    
    for link in soup.find_all('a'):
        href = link.get('href')
        
        # Skip invalid, parent directory, and sorting links
        if not href or href.startswith('?') or href.startswith('#') or href == '../' or href == '/':
            continue

        full_url = urljoin(url, href)
        
        # Ensure we stay within the base URL structure
        if not full_url.startswith(base_url):
            continue

        # Map remote URL structure to local directory structure
        relative_path = unquote(full_url[len(base_url):])
        local_path = os.path.join(base_dir, relative_path.replace('/', os.sep))

        if full_url.endswith('/'):
            crawl_and_download(full_url, base_url, base_dir, session)
        else:
            download_file(session, full_url, local_path)

def main():
    session = requests.Session()
    print(f"Starting download from {TARGET_URL} into '{DOWNLOAD_DIR}' folder...\n")
    crawl_and_download(TARGET_URL, TARGET_URL, DOWNLOAD_DIR, session)
    print("\nDownload complete.")

if __name__ == "__main__":
    main()
