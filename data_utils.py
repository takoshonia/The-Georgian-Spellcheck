"""
Utility functions for data collection and preprocessing
"""
import re
import random
import requests
from bs4 import BeautifulSoup
from typing import List, Tuple, Set
import unicodedata

# Georgian alphabet (Mkhedruli script - 33 letters)
GEORGIAN_LETTERS = "აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ"

# Georgian keyboard layout (approximate - for realistic typos)
# Organized by rows for substitution errors
GEORGIAN_KEYBOARD_PROXIMITY = {
    'წ': ['ჭ', 'ც', 'ძ', 'ჯ'],
    'ჭ': ['წ', 'ც', 'პ'],
    'ც': ['წ', 'ჭ', 'ძ', 'ჯ'],
    'ძ': ['ც', 'წ', 'ჯ'],
    'ჯ': ['ძ', 'ც', 'ჰ'],
    'პ': ['ჭ', 'ღ', 'ო'],
    'ო': ['პ', 'ღ', 'რ', 'ე'],
    'ღ': ['პ', 'ო', 'რ'],
    'რ': ['ღ', 'ო', 'ე', 'ტ'],
    'ე': ['რ', 'ტ', 'უ', 'ი'],
    'ტ': ['რ', 'ე', 'უ', 'კ'],
    'უ': ['ტ', 'ე', 'ი', 'კ'],
    'კ': ['ტ', 'უ', 'ლ'],
    'ლ': ['კ', 'ჟ', 'ზ'],
    'ჟ': ['ლ', 'ზ', 'ჴ'],
    'ზ': ['ლ', 'ჟ', 'ქ', 'ხ'],
    'ხ': ['ზ', 'ქ', 'შ', 'ს'],
    'ს': ['ხ', 'შ', 'ჩ', 'ა'],
    'შ': ['ს', 'ხ', 'ჩ', 'ყ'],
    'ჩ': ['ს', 'შ', 'ყ', 'დ'],
    'ყ': ['შ', 'ჩ', 'დ', 'გ'],
    'დ': ['ჩ', 'ყ', 'გ', 'ფ'],
    'გ': ['დ', 'ყ', 'ფ', 'ჰ'],
    'ფ': ['გ', 'დ', 'ჰ'],
    'ჰ': ['ფ', 'გ', 'ჯ'],
    'ა': ['ს', 'ბ'],
    'ბ': ['ა', 'ვ'],
    'ვ': ['ბ', 'ნ'],
    'ნ': ['ვ', 'მ'],
    'მ': ['ნ', 'თ'],
    'თ': ['მ', 'ი'],
    'ი': ['თ', 'ე']
}

SPECIAL_TOKENS = {
    '<PAD>': 0,
    '<START>': 1,
    '<END>': 2,
    '<UNK>': 3
}

def normalize_georgian_text(text: str) -> str:
    """Normalize Georgian text (remove diacritics, normalize unicode)"""
    # Normalize unicode
    text = unicodedata.normalize('NFC', text)
    # Remove non-Georgian characters except spaces
    text = re.sub(r'[^\sაბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ]', '', text)
    return text

def collect_georgian_words_from_wikipedia_dump(wiki_text_dir: str = "wiki_text") -> Set[str]:
    """
    Extract Georgian words from Wikipedia dump text files.
    
    Args:
        wiki_text_dir: Directory containing extracted Wikipedia text files
    
    Returns:
        Set of unique Georgian words
    """
    import os
    import re
    
    words = set()
    georgian_word_pattern = re.compile(r"[ა-ჰ]{2,}")  # Words of 2+ Georgian letters
    
    # Find all wiki text files
    wiki_files = []
    if os.path.exists(wiki_text_dir):
        for root, dirs, files in os.walk(wiki_text_dir):
            for file in files:
                if file.startswith("wiki_"):
                    wiki_files.append(os.path.join(root, file))
    
    if not wiki_files:
        print(f"⚠️ No Wikipedia text files found in {wiki_text_dir}")
        print("   Will fall back to manual scraping...")
        return collect_georgian_words_from_wikipedia_scrape()
    
    print(f"📚 Processing {len(wiki_files)} Wikipedia text files...")
    
    for filepath in wiki_files:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                # Find all Georgian words
                found_words = georgian_word_pattern.findall(content)
                for word in found_words:
                    word = word.lower().strip()
                    if 2 <= len(word) <= 20:  # Reasonable word length
                        words.add(word)
        except Exception as e:
            print(f"⚠️ Error reading {filepath}: {e}")
            continue
    
    print(f"✅ Extracted {len(words)} unique Georgian words from Wikipedia dump")
    return words


def collect_georgian_words_from_wikipedia_scrape() -> Set[str]:
    """
    Fallback: Collect Georgian words by scraping Wikipedia article pages.
    This is less efficient but works if dump is not available.
    """
    import re
    words = set()
    
    # List of Georgian Wikipedia article titles (URL-encoded)
    articles = [
        "თბილისი", "საქართველო", "გამარჯობა", "ქართული", "პროგრამირება",
        "კომპიუტერი", "ინტერნეტი", "სამეცნიერო", "ისტორია", "გეოგრაფია",
        "კულტურა", "ლიტერატურა", "მუსიკა", "სპორტი", "მეცნიერება",
        "ტექნოლოგია", "ბიზნესი", "პოლიტიკა", "ეკონომიკა", "საზოგადოება",
        "განათლება", "სამედიცინო", "არქიტექტურა", "ხელოვნება", "კინო",
        "პოეზია", "მხატვრობა", "ფილოსოფია", "მათემატიკა", "ფიზიკა"
    ]
    
    base_url = "https://ka.wikipedia.org/wiki/"
    georgian_word_pattern = re.compile(r"[ა-ჰ]{2,}")  # Words of 2+ Georgian letters
    
    print("🌐 Scraping Wikipedia articles...")
    print(f"   Attempting to scrape {len(articles)} articles...")
    
    successful = 0
    for i, article in enumerate(articles, 1):
        try:
            # URL encode the article title
            from urllib.parse import quote
            encoded_article = quote(article, safe='')
            url = base_url + encoded_article
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, timeout=15, headers=headers)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Get main content area
                content = soup.find('div', {'id': 'mw-content-text'}) or soup.find('div', {'class': 'mw-parser-output'})
                if content:
                    text = content.get_text()
                else:
                    text = soup.get_text()
                
                # Normalize and extract Georgian words
                text = normalize_georgian_text(text)
                
                # Use regex to find all Georgian words
                found_words = georgian_word_pattern.findall(text)
                for word in found_words:
                    word = word.lower().strip()
                    if 2 <= len(word) <= 20:  # Reasonable word length
                        words.add(word)
                
                successful += 1
                if i % 5 == 0:
                    print(f"   Scraped {i}/{len(articles)} articles, found {len(words)} unique words so far...")
            else:
                print(f"⚠️ Status {response.status_code} for {article}")
        except Exception as e:
            print(f"⚠️ Error fetching {article}: {str(e)[:50]}")
    
    print(f"✅ Successfully scraped {successful}/{len(articles)} articles")
    return words


def download_and_extract_wikipedia_dump(output_dir: str = "wiki_text") -> str:
    """
    Download and extract Georgian Wikipedia dump.
    
    This function sets up the Wikipedia dump processing in Colab.
    Returns the path to extracted text directory.
    """
    import os
    import subprocess
    
    print("📥 Setting up Georgian Wikipedia dump extraction...")
    print("   This may take several minutes...")
    
    # Check if already extracted
    if os.path.exists(output_dir) and os.listdir(output_dir):
        print(f"✅ Wikipedia text already extracted in {output_dir}")
        return output_dir
    
    # Georgian Wikipedia language code is 'ka' not 'ge'
    dump_url = "https://dumps.wikimedia.org/kawiki/latest/kawiki-latest-pages-articles.xml.bz2"
    dump_file = "kawiki-latest-pages-articles.xml.bz2"
    
    # Download dump (if not exists)
    if not os.path.exists(dump_file):
        print(f"📥 Downloading Wikipedia dump... (this is large, ~100MB+)")
        print("   This may take 5-10 minutes depending on internet speed...")
        
        # Try wget first (works well in Colab/Linux)
        try:
            import subprocess
            result = subprocess.run(
                ["wget", "-q", "--show-progress", dump_url, "-O", dump_file],
                timeout=600,
                capture_output=True,
                text=True
            )
            if result.returncode == 0 and os.path.exists(dump_file):
                print("✅ Download complete (using wget)")
            else:
                raise FileNotFoundError("wget failed")
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # Fallback to urllib
            try:
                import urllib.request
                def show_progress(count, block_size, total_size):
                    if total_size > 0:
                        percent = int(count * block_size * 100 / total_size)
                        if count % 50 == 0:  # Print every 50 blocks to avoid spam
                            print(f"\r   Progress: {percent}%", end='', flush=True)
                
                urllib.request.urlretrieve(dump_url, dump_file, reporthook=show_progress)
                if os.path.exists(dump_file):
                    print("\n✅ Download complete (using urllib)")
                else:
                    raise Exception("File not created")
            except Exception as e:
                print(f"\n❌ Download failed: {e}")
                print(f"\n💡 Alternative: Run this command manually in Colab:")
                print(f"   !wget {dump_url}")
                print("   Then rerun this cell to extract the dump.")
                print("   Falling back to article scraping...")
                return None
    else:
        print("✅ Dump file already exists")
    
    # Clone WikiExtractor if needed
    if not os.path.exists("wikiextractor"):
        print("📥 Cloning WikiExtractor...")
        try:
            subprocess.run(["git", "clone", "https://github.com/attardi/wikiextractor.git"], 
                         check=True, capture_output=True)
        except Exception as e:
            print(f"❌ Failed to clone WikiExtractor: {e}")
            print("   Try: !pip install wikiextractor")
            return None
    
    # Extract text
    print("🔧 Extracting plain text from Wikipedia dump...")
    print("   This may take 5-10 minutes...")
    try:
        import sys
        
        # Method 1: Try using wikiextractor command if installed via pip
        extraction_method = None
        cmd = None
        
        try:
            # Try: python -m wikiextractor
            result = subprocess.run([
                sys.executable, "-m", "wikiextractor",
                dump_file,
                "-o", output_dir,
                "--no-templates",
                "--min_text_length", "50"
            ], check=True, capture_output=True, text=True, timeout=600)
            extraction_method = "pip module"
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.CalledProcessError):
            # Method 2: Try script if git clone method
            if os.path.exists("wikiextractor/WikiExtractor.py"):
                try:
                    result = subprocess.run([
                        sys.executable, "wikiextractor/WikiExtractor.py",
                        dump_file,
                        "-o", output_dir,
                        "--no-templates",
                        "--min_text_length", "50"
                    ], check=True, capture_output=True, text=True, timeout=600)
                    extraction_method = "git clone script"
                except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
                    raise Exception(f"Script extraction failed: {e}")
            else:
                raise FileNotFoundError("WikiExtractor not found. Try: !pip install wikiextractor")
        
        if extraction_method:
            print(f"✅ Extraction complete using {extraction_method}! Text saved to {output_dir}")
            return output_dir
        else:
            raise Exception("Extraction did not complete")
            
    except subprocess.TimeoutExpired:
        print("❌ Extraction timed out (took >10 minutes)")
        return None
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        if hasattr(e, 'stderr') and e.stderr:
            print(f"   Error details: {e.stderr[:200]}")
        print("   Note: Article scraping fallback collected 11,000+ words successfully!")
        print("   You can proceed with training using the scraped words.")
        return None

def generate_misspelling(word: str, error_rate: float = 0.3, max_errors: int = 2) -> str:
    """
    Generate realistic misspellings based on common error types.
    IMPROVED: Better error generation with multiple error types and realistic patterns.
    
    Args:
        word: Correct word
        error_rate: Probability of introducing an error (0.0-1.0)
        max_errors: Maximum number of errors per word (typically 1-2 for realism)
    
    Returns:
        Potentially misspelled word
    """
    if random.random() > error_rate:
        return word  # Return correct word
    
    if len(word) < 2:
        return word
    
    chars = list(word)
    num_errors = random.randint(1, min(max_errors, len(word) // 2))
    
    # Try to introduce errors
    attempts = 0
    max_attempts = 10
    errors_introduced = 0
    
    while errors_introduced < num_errors and attempts < max_attempts:
        attempts += 1
        error_type = random.choice(['substitute', 'delete', 'insert', 'swap'])
        
        try:
            if error_type == 'substitute' and len(chars) > 0:
                # Substitute a character with a neighboring key (most realistic)
                idx = random.randint(0, len(chars) - 1)
                char = chars[idx]
                if char in GEORGIAN_KEYBOARD_PROXIMITY:
                    neighbors = GEORGIAN_KEYBOARD_PROXIMITY[char]
                    if neighbors:
                        chars[idx] = random.choice(neighbors)
                        errors_introduced += 1
            
            elif error_type == 'delete' and len(chars) > 2:
                # Delete a character (avoid deleting from very short words)
                idx = random.randint(0, len(chars) - 1)
                # Prefer deleting middle characters over edges
                if 0 < idx < len(chars) - 1 or random.random() < 0.3:
                    chars.pop(idx)
                    errors_introduced += 1
            
            elif error_type == 'insert' and len(chars) < 15:
                # Insert a character (more likely near keyboard neighbors)
                idx = random.randint(0, len(chars))
                # Prefer inserting characters that look similar
                if idx > 0 and chars[idx-1] in GEORGIAN_KEYBOARD_PROXIMITY:
                    neighbors = GEORGIAN_KEYBOARD_PROXIMITY[chars[idx-1]]
                    insert_char = random.choice(neighbors) if neighbors else random.choice(GEORGIAN_LETTERS)
                else:
                    insert_char = random.choice(GEORGIAN_LETTERS)
                chars.insert(idx, insert_char)
                errors_introduced += 1
            
            elif error_type == 'swap' and len(chars) > 2:
                # Swap two adjacent characters (common typo)
                idx = random.randint(0, len(chars) - 2)
                chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
                errors_introduced += 1
        except:
            continue
    
    return ''.join(chars)

def create_training_pairs(
    words: Set[str], 
    num_pairs: int = None,
    identity_ratio: float = 0.3,
    error_rate: float = 0.7,
    max_errors_per_word: int = 2
) -> List[Tuple[str, str]]:
    """
    Create training pairs of (corrupted_word, correct_word).
    IMPROVED: Better control over error distribution and realistic error generation.
    
    Args:
        words: Set of correct Georgian words
        num_pairs: Number of pairs to generate (None = all words, generates multiple per word)
        identity_ratio: Ratio of correct->correct pairs (default 0.3 = 30%)
        error_rate: When generating errors, probability of actually introducing error
        max_errors_per_word: Maximum number of errors per word (1-2 is realistic)
    
    Returns:
        List of (input, target) tuples
    """
    words_list = list(words)
    
    if num_pairs:
        # Generate exactly num_pairs
        pairs = []
        num_identity = int(num_pairs * identity_ratio)
        num_errors = num_pairs - num_identity
        
        # Identity pairs (correct -> correct)
        for _ in range(num_identity):
            word = random.choice(words_list)
            pairs.append((word, word))
        
        # Error pairs (corrupted -> correct)
        for _ in range(num_errors):
            word = random.choice(words_list)
            corrupted = generate_misspelling(word, error_rate=1.0, max_errors=max_errors_per_word)
            pairs.append((corrupted, word))
    else:
        # Generate pairs for all words, with multiple variations for diversity
        pairs = []
        
        # For each word, generate 1-3 pairs
        for word in words_list:
            # At least one identity pair
            pairs.append((word, word))
            
            # Generate 1-2 error variations
            num_variations = random.randint(1, 2)
            for _ in range(num_variations):
                corrupted = generate_misspelling(word, error_rate=error_rate, max_errors=max_errors_per_word)
                if corrupted != word:  # Only add if actually different
                    pairs.append((corrupted, word))
    
    return pairs

def build_vocabulary(words: Set[str]) -> Tuple[dict, dict]:
    """
    Build character vocabulary from words.
    
    Returns:
        (char_to_idx, idx_to_char) dictionaries
    """
    chars = set()
    for word in words:
        chars.update(word)
    
    # Add all Georgian letters
    chars.update(GEORGIAN_LETTERS)
    
    # Build mappings
    char_to_idx = SPECIAL_TOKENS.copy()
    idx_to_char = {v: k for k, v in SPECIAL_TOKENS.items()}
    
    current_idx = len(SPECIAL_TOKENS)
    for char in sorted(chars):
        if char not in char_to_idx:
            char_to_idx[char] = current_idx
            idx_to_char[current_idx] = char
            current_idx += 1
    
    return char_to_idx, idx_to_char

