# 🎯 Aaron's Job Platform

A beautifully designed, interactive job application platform that aggregates opportunities from multiple sources including email, LinkedIn (via Aimfox), and web scraping using Firecrawl.

## ✨ Features

- **📧 Email Integration**: Automatically scans your aaron@aaronjones.tech inbox for job opportunities
- **💼 LinkedIn Integration**: Connects via Aimfox MCP Server for LinkedIn job discovery
- **🔥 Firecrawl Scraping**: Scrapes job listings from major platforms (Indeed, Glassdoor, ZipRecruiter, etc.)
- **🎯 Smart Matching**: AI-powered job matching based on your profile and skills
- **📊 Beautiful Dashboard**: Modern, dark-themed UI with real-time statistics
- **✅ Application Tracking**: Track which jobs you've applied to with notes
- **📥 Export Functionality**: Export job listings to JSON or CSV
- **🔍 Advanced Filtering**: Filter by source, match score, status, and search terms

## 🚀 Quick Start

### 1. Setup

```bash
cd /home/aaron/.openclaw/workspace/job-platform
./setup.sh
```

### 2. Configure Environment Variables

```bash
# Required for Firecrawl web scraping
export FIRECRAWL_API_KEY="your_firecrawl_api_key"

# Required for email integration
export EMAIL_PASSWORD="your_email_password"

# Optional: For Aimfox LinkedIn integration
export AIMFOX_API_KEY="your_aimfox_api_key"
```

### 3. Start the Server

```bash
python3 server.py
```

### 4. Open in Browser

Navigate to: `http://localhost:8080`

## 📁 Project Structure

```
job-platform/
├── config/
│   └── platform.json          # Platform configuration
├── src/
│   └── aggregator.py          # Job aggregation logic
├── static/
│   └── index.html             # Web interface
├── server.py                  # FastAPI web server
├── setup.sh                   # Setup script
└── README.md                  # This file
```

## 🔧 Configuration

Edit `config/platform.json` to customize:

- **User Profile**: Your name, email, skills, preferences
- **Job Sources**: Enable/disable email, LinkedIn, Firecrawl
- **Scraping Targets**: URLs to scrape with Firecrawl
- **Match Criteria**: Skills and preferences for job matching

## 🌐 API Endpoints

- `GET /api/jobs` - List all jobs with filtering
- `POST /api/jobs/refresh` - Refresh jobs from all sources
- `POST /api/jobs/{id}/apply` - Mark job as applied
- `GET /api/jobs/export` - Export jobs (JSON/CSV)
- `GET /api/stats` - Get platform statistics
- `GET /api/config` - Get configuration
- `POST /api/config` - Update configuration
- `GET /health` - Health check

Full API documentation available at: `http://localhost:8080/docs`

## 🔌 Data Sources

### Email (IMAP)
- Connects to aaron@aaronjones.tech
- Filters for job-related keywords
- Parses job details from email content

### LinkedIn (Aimfox)
- Uses Aimfox MCP Server for API access
- Fetches job listings matching your profile
- Requires Aimfox account with active subscription

### Firecrawl
- Scrapes job listings from configured URLs
- Supports: LinkedIn Jobs, Indeed, Glassdoor, ZipRecruiter, AngelList
- Requires Firecrawl API key

## 🎨 UI Features

- **Dark Theme**: Modern, easy-on-the-eyes design
- **Responsive**: Works on desktop and mobile
- **Real-time Stats**: Live counters for jobs, matches, applications
- **Interactive Cards**: Click any job for detailed view
- **Smart Filtering**: Multi-criteria filtering with instant results
- **Export Options**: Download data in JSON or CSV format

## 🔒 Security Notes

- API keys are stored in environment variables
- Email password is never logged or stored in code
- All API communications use HTTPS
- Session cookies are handled securely

## 📝 Todo / Future Enhancements

- [ ] Automatic application submission
- [ ] Cover letter generation with AI
- [ ] Interview scheduling integration
- [ ] Email notifications for new matches
- [ ] Resume optimization suggestions
- [ ] Application tracking with company responses

## 🤝 Integration with Existing Skills

This platform works alongside the installed skills:
- `job-auto-apply`: For automated application workflows
- `linkedin-cli`: For direct LinkedIn interactions
- `resume-cv-builder`: For resume optimization

## 📞 Support

For issues or questions:
1. Check the API docs at `/docs`
2. Review the health endpoint at `/health`
3. Check logs in the `logs/` directory

---

Built with ❤️ for Aaron Jones