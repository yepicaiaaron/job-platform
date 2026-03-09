#!/usr/bin/env python3
"""
Job Platform - Main Application
Multi-source job aggregation and application platform
"""

import os
import json
import asyncio
import aiohttp
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import imaplib
import email
from email.header import decode_header
import re

class JobSource(Enum):
    EMAIL = "email"
    LINKEDIN = "linkedin"
    FIRECRAWL = "firecrawl"
    INDEED = "indeed"
    GLASSDOOR = "glassdoor"

@dataclass
class JobListing:
    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    source: str
    posted_date: str
    salary_range: Optional[str] = None
    match_score: float = 0.0
    applied: bool = False
    notes: str = ""
    
    def to_dict(self):
        return asdict(self)

class JobAggregator:
    def __init__(self, config_path: str = "config/platform.json"):
        self.config = self._load_config(config_path)
        self.jobs: List[JobListing] = []
        self.firecrawl_api_key = os.getenv("FIRECRAWL_API_KEY", "")
        self.email_password = os.getenv("EMAIL_PASSWORD", "")
        self.aimfox_api_key = os.getenv("AIMFOX_API_KEY", "")
        
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            return json.load(f)
    
    async def aggregate_all(self):
        """Aggregate jobs from all configured sources"""
        tasks = []
        
        if self.config["sources"]["email"]["enabled"]:
            tasks.append(self._fetch_email_jobs())
        
        if self.config["sources"]["firecrawl"]["enabled"]:
            tasks.append(self._fetch_firecrawl_jobs())
        
        if self.config["sources"]["linkedin"]["enabled"]:
            tasks.append(self._fetch_linkedin_jobs())
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, list):
                self.jobs.extend(result)
            elif isinstance(result, Exception):
                print(f"Error fetching jobs: {result}")
        
        # Remove duplicates and sort by match score
        self._deduplicate_jobs()
        self._calculate_match_scores()
        self.jobs.sort(key=lambda x: x.match_score, reverse=True)
        
        return self.jobs
    
    async def _fetch_email_jobs(self) -> List[JobListing]:
        """Fetch job listings from email"""
        jobs = []
        
        try:
            # Connect to IMAP server
            imap = imaplib.IMAP4_SSL("imap.gmail.com")
            imap.login(self.config["user_profile"]["email"], self.email_password)
            
            # Search for job-related emails
            keywords = self.config["sources"]["email"]["filter_keywords"]
            search_criteria = ' OR '.join([f'SUBJECT "{kw}"' for kw in keywords])
            
            imap.select("INBOX")
            _, messages = imap.search(None, f'({search_criteria})')
            
            for msg_num in messages[0].split()[-20:]:  # Last 20 matching emails
                _, msg_data = imap.fetch(msg_num, "(RFC822)")
                email_body = msg_data[0][1]
                email_message = email.message_from_bytes(email_body)
                
                # Parse job info from email
                job = self._parse_email_job(email_message)
                if job:
                    jobs.append(job)
            
            imap.close()
            imap.logout()
            
        except Exception as e:
            print(f"Email fetch error: {e}")
        
        return jobs
    
    def _parse_email_job(self, email_message) -> Optional[JobListing]:
        """Parse job information from an email"""
        subject = self._decode_email_header(email_message["Subject"])
        body = self._get_email_body(email_message)
        
        # Extract job details using regex patterns
        company_match = re.search(r'(?:at|from|with)\s+([A-Z][A-Za-z0-9\s&]+)', subject + " " + body)
        title_match = re.search(r'(Software|Engineer|Developer|Manager|Designer|Analyst)', subject)
        
        if company_match and title_match:
            return JobListing(
                id=f"email_{email_message['Message-ID']}",
                title=title_match.group(0),
                company=company_match.group(1).strip(),
                location="Unknown",
                description=body[:500],
                url="",
                source=JobSource.EMAIL.value,
                posted_date=email_message["Date"]
            )
        return None
    
    def _decode_email_header(self, header):
        decoded = decode_header(header)
        return decoded[0][0].decode(decoded[0][1]) if decoded[0][1] else decoded[0][0]
    
    def _get_email_body(self, email_message):
        body = ""
        if email_message.is_multipart():
            for part in email_message.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode()
                    break
        else:
            body = email_message.get_payload(decode=True).decode()
        return body
    
    async def _fetch_firecrawl_jobs(self) -> List[JobListing]:
        """Fetch jobs using Firecrawl API"""
        jobs = []
        
        if not self.firecrawl_api_key:
            print("Firecrawl API key not configured")
            return jobs
        
        sources = self.config["sources"]["firecrawl"]["sources"]
        
        async with aiohttp.ClientSession() as session:
            for source in sources:
                try:
                    # Firecrawl API call
                    async with session.post(
                        "https://api.firecrawl.dev/v1/scrape",
                        headers={"Authorization": f"Bearer {self.firecrawl_api_key}"},
                        json={
                            "url": source,
                            "formats": ["markdown"],
                            "onlyMainContent": True
                        }
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            # Parse job listings from scraped content
                            parsed_jobs = self._parse_firecrawl_content(data, source)
                            jobs.extend(parsed_jobs)
                            
                except Exception as e:
                    print(f"Firecrawl error for {source}: {e}")
        
        return jobs
    
    def _parse_firecrawl_content(self, data: Dict, source: str) -> List[JobListing]:
        """Parse job listings from Firecrawl scraped content"""
        jobs = []
        content = data.get("data", {}).get("markdown", "")
        
        # Basic parsing - in production, use more sophisticated extraction
        job_patterns = re.findall(
            r'##?\s*([^\n]+)\n[^\n]*(?:at|@)\s*([^\n]+)\n[^\n]*(?:location|remote)?[:\s]*([^\n]+)',
            content,
            re.IGNORECASE
        )
        
        for i, (title, company, location) in enumerate(job_patterns[:10]):
            jobs.append(JobListing(
                id=f"firecrawl_{source}_{i}",
                title=title.strip(),
                company=company.strip(),
                location=location.strip(),
                description="",
                url=source,
                source=JobSource.FIRECRAWL.value,
                posted_date=datetime.now().isoformat()
            ))
        
        return jobs
    
    async def _fetch_linkedin_jobs(self) -> List[JobListing]:
        """Fetch jobs from LinkedIn via CLI or Aimfox"""
        jobs = []
        
        # Try Aimfox integration first
        if self.config["sources"]["linkedin"]["use_aimfox"] and self.aimfox_api_key:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        "https://api.aimfox.com/v1/jobs",
                        headers={"Authorization": f"Bearer {self.aimfox_api_key}"}
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            for job_data in data.get("jobs", []):
                                jobs.append(JobListing(
                                    id=f"linkedin_{job_data['id']}",
                                    title=job_data["title"],
                                    company=job_data["company"],
                                    location=job_data.get("location", "Remote"),
                                    description=job_data.get("description", ""),
                                    url=job_data.get("url", ""),
                                    source=JobSource.LINKEDIN.value,
                                    posted_date=job_data.get("posted_date", datetime.now().isoformat())
                                ))
            except Exception as e:
                print(f"Aimfox LinkedIn error: {e}")
        
        return jobs
    
    def _deduplicate_jobs(self):
        """Remove duplicate job listings"""
        seen = set()
        unique_jobs = []
        
        for job in self.jobs:
            key = f"{job.title.lower()}_{job.company.lower()}"
            if key not in seen:
                seen.add(key)
                unique_jobs.append(job)
        
        self.jobs = unique_jobs
    
    def _calculate_match_scores(self):
        """Calculate match scores based on user profile"""
        user_skills = set(skill.lower() for skill in self.config["user_profile"]["skills"])
        
        for job in self.jobs:
            score = 0.0
            job_text = f"{job.title} {job.description}".lower()
            
            # Skill matching
            matched_skills = sum(1 for skill in user_skills if skill in job_text)
            score += (matched_skills / len(user_skills)) * 0.6
            
            # Title relevance
            if self.config["user_profile"]["title"].lower() in job_text:
                score += 0.2
            
            # Location preference
            if self.config["user_profile"]["location"].lower() in job.location.lower():
                score += 0.2
            
            job.match_score = min(score, 1.0)
    
    def get_jobs(self, filters: Dict = None) -> List[Dict]:
        """Get jobs with optional filtering"""
        filtered_jobs = self.jobs
        
        if filters:
            if "source" in filters:
                filtered_jobs = [j for j in filtered_jobs if j.source == filters["source"]]
            if "min_score" in filters:
                filtered_jobs = [j for j in filtered_jobs if j.match_score >= filters["min_score"]]
            if "applied" in filters:
                filtered_jobs = [j for j in filtered_jobs if j.applied == filters["applied"]]
        
        return [job.to_dict() for job in filtered_jobs]
    
    def mark_applied(self, job_id: str, notes: str = ""):
        """Mark a job as applied"""
        for job in self.jobs:
            if job.id == job_id:
                job.applied = True
                job.notes = notes
                return True
        return False
    
    def export_jobs(self, format: str = "json") -> str:
        """Export jobs to various formats"""
        if format == "json":
            return json.dumps([job.to_dict() for job in self.jobs], indent=2)
        elif format == "csv":
            import csv
            import io
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Title", "Company", "Location", "Match Score", "Source", "URL"])
            for job in self.jobs:
                writer.writerow([job.title, job.company, job.location, job.match_score, job.source, job.url])
            return output.getvalue()
        return ""

# Initialize aggregator
aggregator = JobAggregator()

if __name__ == "__main__":
    # Test the aggregator
    asyncio.run(aggregator.aggregate_all())
    print(f"Aggregated {len(aggregator.jobs)} jobs")
    for job in aggregator.jobs[:5]:
        print(f"- {job.title} at {job.company} (Score: {job.match_score:.2f})")