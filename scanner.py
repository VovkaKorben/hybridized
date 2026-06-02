import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

SIZE_POS = 120
AGE_POS = 140

class Node:
    def __init__(self, name, is_dir=False):
        self.name = name
        self.is_dir = is_dir
        self.size = 0
        self.age = ""
        self.children = {}

def format_age(last_modified):
    if not last_modified:
        return ""
    try:
        dt = parsedate_to_datetime(last_modified)
        now = datetime.now(timezone.utc)
        delta = now - dt
        days = delta.days
        if days >= 365:
            return f"{days // 365}y"
        elif days >= 30:
            return f"{days // 30}m"
        else:
            return f"{max(0, days)}d"
    except Exception:
        return ""

def get_file_info(session, url):
    # Fetch file size and age using HEAD request
    try:
        response = session.head(url, allow_redirects=True, timeout=10)
        size = int(response.headers.get('content-length', 0))
        age = format_age(response.headers.get('last-modified'))
        return size, age
    except Exception:
        return 0, ""

def format_size(size):
    # Always format in MB with 1 decimal place
    size_mb = size / (1024.0 * 1024.0)
    return f"{size_mb:.1f} MB"

def scan_directory(url, name, session):
    print(f"Scanning: {unquote(url)}")
    node = Node(name, is_dir=True)
    
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return node

    soup = BeautifulSoup(response.text, 'html.parser')
    
    for link in soup.find_all('a'):
        href = link.get('href')
        
        # Skip invalid, parent directory, and sorting links
        if not href or href.startswith('?') or href.startswith('#') or href == '../' or href == '/':
            continue

        full_url = urljoin(url, href)
        
        # Ensure we stay within the base URL structure
        if not full_url.startswith(url):
            continue

        # Decode URL encoding for readable names
        child_name = unquote(href.strip('/'))

        if full_url.endswith('/'):
            child_node = scan_directory(full_url, child_name, session)
            node.children[child_name] = child_node
            node.size += child_node.size
        else:
            file_size, file_age = get_file_info(session, full_url)
            child_node = Node(child_name, is_dir=False)
            child_node.size = file_size
            child_node.age = file_age
            node.children[child_name] = child_node
            node.size += file_size

    return node

def write_tree(node, file, indent=0):
    if node.is_dir:
        # TODO: Remove this line to hide the parent separator
        file.write('-' * AGE_POS + '\n')
        
    indent_str = '\t' * indent
    size_str = format_size(node.size)
    
    name_str = f"{indent_str}{node.name}"
    # Calculate visual length assuming tab size is 4 for alignment
    visual_length_name = (indent * 4) + len(node.name)
    
    pad_size = max(1, SIZE_POS - visual_length_name - len(size_str))
    visual_length_after_size = visual_length_name + pad_size + len(size_str)
    
    if node.age:
        pad_age = max(1, AGE_POS - visual_length_after_size - len(node.age))
        file.write(f"{name_str}{' ' * pad_size}{size_str}{' ' * pad_age}{node.age}\n")
    else:
        file.write(f"{name_str}{' ' * pad_size}{size_str}\n")
    
    # Write children sorted alphabetically
    for child_name in sorted(node.children.keys()):
        write_tree(node.children[child_name], file, indent + 1)

def main():
    start_url = "https://files.hybridized.org/sets/"
    output_file = "tree_output.txt"
    
    session = requests.Session()
    root_name = unquote(start_url.strip('/').split('/')[-1])
    
    print("Starting tree scan...")
    root_node = scan_directory(start_url, root_name, session)
    
    print(f"Writing results to {output_file}...")
    with open(output_file, 'w', encoding='utf-8') as f:
        write_tree(root_node, f)
    print("Done.")

if __name__ == "__main__":
    main()
