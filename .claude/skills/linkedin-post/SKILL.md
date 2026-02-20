# LinkedIn Post Skill

Create real LinkedIn posts using browser automation (Playwright).

## Environment Variables

```bash
LINKEDIN_EMAIL=your.email@example.com
LINKEDIN_PASSWORD=your-password
```

## Install Dependencies

```bash
pip install playwright
playwright install chromium
```

## Usage

```bash
python scripts/post_linkedin.py --content "Your post content here"
python scripts/post_linkedin.py --content "Post" --visibility public
```

## Visibility Options

- `public` (default)
- `connections`
- `private`

## Output

JSON: `{"status": "success"|"error", "post_id": "...", "error": "..."}`
