"""
utils/job_generator.py
======================
Generates 100 diverse job description JSON files spanning multiple industries and roles.
"""

import os
import json

# Define the 100 job roles across different categories
job_profiles = [
    # 1. SOFTWARE DEVELOPMENT & ENGINEERING (15 roles)
    {
        "title": "Frontend Engineer",
        "department": "Engineering",
        "required_skills": ["React", "JavaScript", "HTML", "CSS", "TypeScript"],
        "preferred_skills": ["Next.js", "Redux", "Tailwind CSS", "Jest"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Responsible for developing user-facing web applications using React and TypeScript. Collaboration with UI/UX designers is key."
    },
    {
        "title": "Backend Developer",
        "department": "Engineering",
        "required_skills": ["Node.js", "Express", "SQL", "Git", "REST APIs"],
        "preferred_skills": ["PostgreSQL", "Redis", "Docker", "AWS"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Build scalable backend APIs and design relational database schemas. Strong experience in Node.js and SQL is required."
    },
    {
        "title": "Full Stack Developer",
        "department": "Engineering",
        "required_skills": ["React", "Node.js", "JavaScript", "SQL", "Git"],
        "preferred_skills": ["TypeScript", "MongoDB", "Docker", "GraphQL"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Design and build complete web applications from frontend interface to backend services."
    },
    {
        "title": "Mobile App Developer (iOS)",
        "department": "Engineering",
        "required_skills": ["Swift", "UIKit", "Git", "CocoaPods", "REST APIs"],
        "preferred_skills": ["SwiftUI", "CoreData", "Objective-C", "CI/CD"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Design and develop high-performance native iOS applications for mobile and tablet devices."
    },
    {
        "title": "Mobile App Developer (Android)",
        "department": "Engineering",
        "required_skills": ["Kotlin", "Java", "Android SDK", "Git", "Retrofit"],
        "preferred_skills": ["Jetpack Compose", "Coroutines", "Dagger Hilt", "Firebase"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Develop and maintain robust Kotlin-based Android applications. Implement material design components."
    },
    {
        "title": "QA Automation Engineer",
        "department": "Engineering",
        "required_skills": ["Selenium", "Python", "QA", "Git", "Test Cases"],
        "preferred_skills": ["Cypress", "Jenkins", "Postman", "SQL"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Design automation test suites and perform manual regression checks to ensure product quality."
    },
    {
        "title": "Embedded Systems Engineer",
        "department": "Engineering",
        "required_skills": ["C", "C++", "Microcontrollers", "RTOS", "Debugging"],
        "preferred_skills": ["Linux", "I2C", "SPI", "FPGA"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Write firmware for low-power embedded controllers, sensor networks, and IoT hardware platforms."
    },
    {
        "title": "Security Engineer",
        "department": "Information Security",
        "required_skills": ["Cybersecurity", "Network Security", "Cryptography", "Firewalls", "Linux"],
        "preferred_skills": ["Penetration Testing", "AWS", "Python", "CISSP"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Perform security threat modeling, monitor network integrity, and implement cryptography protocols."
    },
    {
        "title": "Systems Administrator",
        "department": "IT Operations",
        "required_skills": ["Linux", "Windows Server", "Active Directory", "Scripting", "Networking"],
        "preferred_skills": ["Bash", "PowerShell", "DNS", "Virtualization"],
        "min_experience": 3,
        "min_education": "Associate's Degree",
        "description": "Maintain company server infrastructure, user directories, system backups, and network policies."
    },
    {
        "title": "Network Engineer",
        "department": "IT Operations",
        "required_skills": ["Routing", "Switching", "Firewalls", "VPN", "Cisco"],
        "preferred_skills": ["CCNA", "Wireshark", "BGP", "SDN"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Configure, test, and troubleshoot enterprise networks and secure VPN endpoints."
    },
    {
        "title": "Cloud Architect",
        "department": "Engineering",
        "required_skills": ["AWS", "Cloud Infrastructure", "Terraform", "Security", "Linux"],
        "preferred_skills": ["Kubernetes", "Azure", "Docker", "Ansible"],
        "min_experience": 6,
        "min_education": "Bachelor's Degree",
        "description": "Design high-availability, fault-tolerant cloud architectures and orchestrate microservices deployments."
    },
    {
        "title": "Database Administrator",
        "department": "IT Operations",
        "required_skills": ["SQL", "Database Administration", "Backup & Recovery", "Optimization", "Linux"],
        "preferred_skills": ["PostgreSQL", "Oracle", "NoSQL", "PL/SQL"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Oversee indexing, cluster replication, backup automation, and performance tuning for production databases."
    },
    {
        "title": "Java Developer",
        "department": "Engineering",
        "required_skills": ["Java", "Spring Boot", "SQL", "Git", "Maven"],
        "preferred_skills": ["Hibernate", "Microservices", "Docker", "Kafka"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Develop scalable Spring Boot microservices and enterprise backend platforms."
    },
    {
        "title": "C++ Engineer",
        "department": "Engineering",
        "required_skills": ["C++", "STL", "Multithreading", "Memory Management", "Git"],
        "preferred_skills": ["CMake", "Linux", "Qt", "High-Frequency Trading"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Develop high-performance, low-latency C++ components for rendering engines or network sockets."
    },
    {
        "title": "Salesforce Developer",
        "department": "Business Applications",
        "required_skills": ["Apex", "Visualforce", "Lightning Web Components", "Salesforce", "SQL"],
        "preferred_skills": ["SOQL", "Git", "REST APIs"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Customize and build solutions on the Salesforce CRM platform using Apex and LWC."
    },

    # 2. DATA SCIENCE & AI (10 roles)
    {
        "title": "Data Analyst",
        "department": "Data",
        "required_skills": ["SQL", "Excel", "Tableau", "Python", "Statistics"],
        "preferred_skills": ["PowerBI", "Pandas", "R", "A/B Testing"],
        "min_experience": 2,
        "min_education": "Bachelor's Degree",
        "description": "Query structured databases to clean datasets, build dashboard visualizations, and extract insights."
    },
    {
        "title": "Data Scientist",
        "department": "Data",
        "required_skills": ["Python", "SQL", "Machine Learning", "Pandas", "Scikit-Learn"],
        "preferred_skills": ["Deep Learning", "R", "Tableau", "Apache Spark"],
        "min_experience": 3,
        "min_education": "Master's Degree",
        "description": "Build predictive models and classification algorithms to solve complex business problems."
    },
    {
        "title": "Machine Learning Engineer",
        "department": "AI Research",
        "required_skills": ["Python", "PyTorch", "TensorFlow", "Machine Learning", "Git"],
        "preferred_skills": ["MLOps", "Docker", "CUDA", "Kubernetes"],
        "min_experience": 4,
        "min_education": "Master's Degree",
        "description": "Design, deploy, and scale deep learning neural networks in cloud production environments."
    },
    {
        "title": "Data Engineer",
        "department": "Data",
        "required_skills": ["SQL", "Python", "ETL", "Data Pipelines", "Apache Spark"],
        "preferred_skills": ["Airflow", "Redshift", "Snowflake", "Docker"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Build and maintain data pipeline architectures (ETL) to feed large analytics warehouses."
    },
    {
        "title": "NLP Scientist",
        "department": "AI Research",
        "required_skills": ["Python", "NLP", "Transformers", "PyTorch", "Git"],
        "preferred_skills": ["Hugging Face", "LLMs", "BERT", "Spacy"],
        "min_experience": 4,
        "min_education": "Ph.D.",
        "description": "Develop and tune large language models, tokenizer structures, and text embedding architectures."
    },
    {
        "title": "Computer Vision Engineer",
        "department": "AI Research",
        "required_skills": ["Python", "OpenCV", "Deep Learning", "PyTorch", "C++"],
        "preferred_skills": ["YOLO", "TensorRT", "Object Detection"],
        "min_experience": 3,
        "min_education": "Master's Degree",
        "description": "Build object detection, image classification, and segmentation pipelines for edge-AI hardware."
    },
    {
        "title": "BI Developer",
        "department": "Data",
        "required_skills": ["SQL", "PowerBI", "SSIS", "Data Warehousing", "ETL"],
        "preferred_skills": ["DAX", "Tableau", "Excel"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Develop and manage corporate dashboards, data warehouses, and automated extraction logic."
    },
    {
        "title": "Analytics Manager",
        "department": "Data",
        "required_skills": ["SQL", "Statistics", "A/B Testing", "Project Management", "Leadership"],
        "preferred_skills": ["Python", "Tableau", "Product Analytics"],
        "min_experience": 6,
        "min_education": "Bachelor's Degree",
        "description": "Lead a team of analysts, scope research tasks, and present business metrics to executives."
    },
    {
        "title": "AI Product Manager",
        "department": "Product",
        "required_skills": ["Product Management", "AI", "Agile", "User Research", "Roadmapping"],
        "preferred_skills": ["Machine Learning", "SQL", "UX Design"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Define feature roadmaps for AI-powered SaaS modules, writing technical requirements and aligning stakeholders."
    },
    {
        "title": "AI Ethicist",
        "department": "Compliance",
        "required_skills": ["AI Governance", "Ethics", "Policy Research", "Compliance", "Risk Assessment"],
        "preferred_skills": ["Machine Learning", "Law", "Data Privacy"],
        "min_experience": 4,
        "min_education": "Master's Degree",
        "description": "Audit model training pipelines for bias, coordinate AI safety compliance, and write ethics charters."
    },

    # 3. DEVOPS & INFRASTRUCTURE (5 roles)
    {
        "title": "DevOps Engineer",
        "department": "Engineering",
        "required_skills": ["Docker", "Kubernetes", "Linux", "CI/CD", "AWS"],
        "preferred_skills": ["Terraform", "Jenkins", "Python", "Prometheus"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Automate deployment pipelines and manage cloud-based Kubernetes microservices cluster scale."
    },
    {
        "title": "Site Reliability Engineer (SRE)",
        "department": "Engineering",
        "required_skills": ["Linux", "Python", "Prometheus", "Kubernetes", "Troubleshooting"],
        "preferred_skills": ["Go", "Grafana", "Terraform", "Incidents Management"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Measure service level indicators (SLIs), resolve server crashes, and optimize microservice runtimes."
    },
    {
        "title": "Platform Engineer",
        "department": "Engineering",
        "required_skills": ["Kubernetes", "Terraform", "Go", "GitOps", "AWS"],
        "preferred_skills": ["ArgoCD", "Helm", "Internal Developer Platforms"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Build internal developer templates, automate cloud accounts provisioning, and design clusters."
    },
    {
        "title": "Cloud Security Specialist",
        "department": "Information Security",
        "required_skills": ["IAM", "AWS Security", "Kubernetes", "Firewalls", "Compliance"],
        "preferred_skills": ["Terraform", "DevSecOps", "SIEM"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Implement AWS IAM policies, audit Docker containers for vulnerability, and deploy firewalls."
    },
    {
        "title": "System Administrator (Linux)",
        "department": "IT Operations",
        "required_skills": ["Linux", "Bash", "Apache", "SSH", "Networking"],
        "preferred_skills": ["Nginx", "Docker", "Ansible"],
        "min_experience": 3,
        "min_education": "Associate's Degree",
        "description": "Manage virtual servers, partition storage, patch packages, and manage users."
    },

    # 4. PRODUCT & PROJECT MANAGEMENT (10 roles)
    {
        "title": "Product Manager",
        "department": "Product",
        "required_skills": ["Product Management", "Agile", "User Research", "Roadmapping", "Jira"],
        "preferred_skills": ["SQL", "Figma", "A/B Testing"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Scope target client profiles, manage feature pipelines, and write functional development briefs."
    },
    {
        "title": "Technical Product Manager",
        "department": "Product",
        "required_skills": ["Product Management", "APIs", "Agile", "SQL", "System Design"],
        "preferred_skills": ["Python", "Jira", "Technical Writing"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Bridge engineering and business, managing API roadmaps, databases configurations, and services integrations."
    },
    {
        "title": "Project Manager",
        "department": "Operations",
        "required_skills": ["Project Management", "Scheduling", "Budgeting", "Risk Management", "Communications"],
        "preferred_skills": ["PMP", "Asana", "MS Project"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Coordinate project sprints, manage client budgets, audit deadlines, and compile client summaries."
    },
    {
        "title": "Scrum Master",
        "department": "Product",
        "required_skills": ["Scrum", "Agile", "Jira", "Facilitation", "Conflict Resolution"],
        "preferred_skills": ["CSM", "Kanban", "Metrics Tracking"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Facilitate daily standups, sprint reviews, and retrospect sessions. Clean bottlenecks."
    },
    {
        "title": "Product Owner",
        "department": "Product",
        "required_skills": ["Product Backlog", "Agile", "User Stories", "Jira", "Prioritization"],
        "preferred_skills": ["Scrum", "SQL", "UX Basics"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Manage backlog priorities, translate roadmap inputs into technical user stories, and check features."
    },
    {
        "title": "Director of Product",
        "department": "Product",
        "required_skills": ["Product Management", "Leadership", "Product Strategy", "Budgeting", "Roadmapping"],
        "preferred_skills": ["MBA", "Market Analysis", "Mentorship"],
        "min_experience": 8,
        "min_education": "Bachelor's Degree",
        "description": "Manage the product management division, set product portfolios strategy, and coordinate budgets."
    },
    {
        "title": "Agile Coach",
        "department": "Operations",
        "required_skills": ["Agile", "Scrum", "Mentorship", "Training", "Kanban"],
        "preferred_skills": ["SPC", "Scale Agile", "Leadership Coaching"],
        "min_experience": 6,
        "min_education": "Bachelor's Degree",
        "description": "Train development squads in agile methodologies and coordinate cross-department agile transformations."
    },
    {
        "title": "Program Manager",
        "department": "Operations",
        "required_skills": ["Program Management", "Stakeholder Management", "Resource Planning", "Budgeting", "Risk Management"],
        "preferred_skills": ["PMP", "SQL", "Change Management"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Manage parallel corporate projects, balance cross-functional teams resources, and present updates."
    },
    {
        "title": "Release Manager",
        "department": "IT Operations",
        "required_skills": ["Release Management", "CI/CD", "Git", "Agile", "Coordination"],
        "preferred_skills": ["Docker", "Jenkins", "System Administration"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Coordinate version releases, maintain launch timelines, and manage deployment signoffs."
    },
    {
        "title": "Operations Lead",
        "department": "Operations",
        "required_skills": ["Operations", "Process Improvement", "Team Management", "KPI Tracking", "Budgeting"],
        "preferred_skills": ["Six Sigma", "Excel", "Data Analytics"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Direct daily business functions, audit workflow throughput, and coordinate process optimizations."
    },

    # 5. DESIGN & CREATIVE (10 roles)
    {
        "title": "UI/UX Designer",
        "department": "Design",
        "required_skills": ["Figma", "Wireframing", "Prototyping", "User Research", "UI Design"],
        "preferred_skills": ["Adobe Illustrator", "CSS", "HTML", "User Testing"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Design wireframes, build high-fidelity interactive user interfaces, and run customer usability tests."
    },
    {
        "title": "Graphic Designer",
        "department": "Design",
        "required_skills": ["Adobe Photoshop", "Adobe Illustrator", "InDesign", "Typography", "Visual Identity"],
        "preferred_skills": ["Figma", "After Effects", "Branding"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Create marketing collaterals, digital banners, print media layout designs, and corporate guidelines."
    },
    {
        "title": "Brand Designer",
        "department": "Design",
        "required_skills": ["Branding", "Adobe Illustrator", "Typography", "Vector Design", "Logo Design"],
        "preferred_skills": ["Packaging Design", "Figma", "Art Direction"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Develop visual brand identities, craft logos, define color spaces, and design brand elements."
    },
    {
        "title": "Motion Designer",
        "department": "Design",
        "required_skills": ["After Effects", "Premiere Pro", "Motion Graphics", "Video Editing", "Storyboard"],
        "preferred_skills": ["Cinema 4D", "Blender", "Illustrator"],
        "min_experience": 3,
        "min_education": "Associate's Degree",
        "description": "Animate user interfaces, export promotional videos, and compile video loops for digital signs."
    },
    {
        "title": "Product Designer",
        "department": "Design",
        "required_skills": ["Figma", "UX Design", "Product Strategy", "User Research", "Interaction Design"],
        "preferred_skills": ["HTML/CSS", "Prototyping Tools", "A/B Testing"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Own feature designs end-to-end, managing user journeys, wireframes, and design components library."
    },
    {
        "title": "UX Researcher",
        "department": "Design",
        "required_skills": ["User Research", "Usability Testing", "Data Analysis", "Interviews", "Personas"],
        "preferred_skills": ["SQL", "Quantitative Analysis", "Survey Design"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Organize candidate tests, write user persona maps, compile field metrics, and present insight summaries."
    },
    {
        "title": "Creative Director",
        "department": "Design",
        "required_skills": ["Art Direction", "Design Leadership", "Branding", "Team Management", "Concept Design"],
        "preferred_skills": ["After Effects", "Copywriting", "Marketing Strategy"],
        "min_experience": 8,
        "min_education": "Bachelor's Degree",
        "description": "Lead the design department, supervise campaign designs, and maintain aesthetic standards."
    },
    {
        "title": "Video Editor",
        "department": "Design",
        "required_skills": ["Premiere Pro", "After Effects", "Color Grading", "Audio Editing", "Video Production"],
        "preferred_skills": ["DaVinci Resolve", "Photoshop", "Storyboarding"],
        "min_experience": 3,
        "min_education": "Associate's Degree",
        "description": "Cut promotional video clips, balance audio tracks, grade colors, and export video assets."
    },
    {
        "title": "Illustrator",
        "department": "Design",
        "required_skills": ["Drawing", "Adobe Illustrator", "Digital Painting", "Vector Illustration", "Photoshop"],
        "preferred_skills": ["Procreate", "Concept Art", "Texturing"],
        "min_experience": 3,
        "min_education": "Associate's Degree",
        "description": "Draw custom digital illustrations, design concept art, and render vectors for marketing campaigns."
    },
    {
        "title": "Web Designer",
        "department": "Design",
        "required_skills": ["Figma", "HTML", "CSS", "Responsive Design", "UI Design"],
        "preferred_skills": ["Webflow", "WordPress", "JavaScript"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Design custom web layouts, optimize sites for mobile viewports, and launch landing pages."
    },

    # 6. MARKETING & CONTENT (10 roles)
    {
        "title": "Marketing Manager",
        "department": "Marketing",
        "required_skills": ["Marketing Strategy", "Campaign Management", "SEO", "Analytics", "Budgeting"],
        "preferred_skills": ["Google Analytics", "Copywriting", "HubSpot"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Design omni-channel campaigns, allocate marketing budgets, audit lead analytics, and direct campaigns."
    },
    {
        "title": "SEO Specialist",
        "department": "Marketing",
        "required_skills": ["SEO", "Keyword Research", "Google Analytics", "Search Console", "Content Strategy"],
        "preferred_skills": ["Link Building", "Semrush", "HTML"],
        "min_experience": 2,
        "min_education": "Bachelor's Degree",
        "description": "Optimize metadata structures, perform keyword auditing, and develop link building profiles."
    },
    {
        "title": "Content Writer",
        "department": "Marketing",
        "required_skills": ["Copywriting", "SEO", "Editing", "Content Strategy", "Research"],
        "preferred_skills": ["WordPress", "Social Media", "Technical Writing"],
        "min_experience": 2,
        "min_education": "Bachelor's Degree",
        "description": "Write original blog pieces, draft advertising copies, edit whitepapers, and build content calendars."
    },
    {
        "title": "Social Media Manager",
        "department": "Marketing",
        "required_skills": ["Social Media", "Content Creation", "Analytics", "Community Management", "Copywriting"],
        "preferred_skills": ["Canva", "Video Editing", "Paid Ads"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Manage corporate social media accounts, draft captions, and respond to community messages."
    },
    {
        "title": "Growth Marketer",
        "department": "Marketing",
        "required_skills": ["Growth Hacking", "A/B Testing", "Google Ads", "SQL", "Google Analytics"],
        "preferred_skills": ["Python", "HTML/CSS", "SEO"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Manage marketing experiments, optimize conversion funnels, and manage paid ads campaigns."
    },
    {
        "title": "PR Specialist",
        "department": "Marketing",
        "required_skills": ["Public Relations", "Press Releases", "Communications", "Media Relations", "Crisis Management"],
        "preferred_skills": ["Event Planning", "Copywriting", "Brand Strategy"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Draft public statements, maintain media relationships, and organize press events."
    },
    {
        "title": "Email Marketer",
        "department": "Marketing",
        "required_skills": ["Email Marketing", "Copywriting", "Mailchimp", "Segmentation", "A/B Testing"],
        "preferred_skills": ["HTML", "HubSpot", "Marketing Automation"],
        "min_experience": 2,
        "min_education": "Bachelor's Degree",
        "description": "Design email campaigns, write promotional copies, segment user audiences, and analyze metrics."
    },
    {
        "title": "Brand Manager",
        "department": "Marketing",
        "required_skills": ["Brand Strategy", "Market Research", "Campaign Management", "Budgeting", "Product Positioning"],
        "preferred_skills": ["Creative Direction", "SQL", "Public Relations"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Maintain brand guidelines, launch product campaigns, and perform market segmentation studies."
    },
    {
        "title": "Product Marketing Manager",
        "department": "Marketing",
        "required_skills": ["Product Marketing", "Product Positioning", "Go-To-Market", "Market Research", "Sales Enablement"],
        "preferred_skills": ["Content Creation", "SQL", "Project Management"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Define product positioning value propositions, compile GTM briefs, and design sales guides."
    },
    {
        "title": "Copywriter",
        "department": "Marketing",
        "required_skills": ["Copywriting", "Advertising", "Creative Writing", "Editing", "Proofreading"],
        "preferred_skills": ["SEO", "Content Strategy", "Figma"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Draft slogans, write website sales text, outline ad copies, and proofread content."
    },

    # 7. SALES & CUSTOMER SUCCESS (10 roles)
    {
        "title": "Sales Development Representative",
        "department": "Sales",
        "required_skills": ["Lead Generation", "Cold Calling", "Email Outreach", "Salesforce", "Communication"],
        "preferred_skills": ["HubSpot", "Negotiation", "CRM Management"],
        "min_experience": 1,
        "min_education": "High School Diploma",
        "description": "Identify new sales leads, organize outbound campaigns, and schedule product demonstrations."
    },
    {
        "title": "Account Executive",
        "department": "Sales",
        "required_skills": ["B2B Sales", "Negotiation", "Sales Closing", "Salesforce", "Product Demo"],
        "preferred_skills": ["Enterprise Sales", "CRM", "Contracting"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Own sales cycles, negotiate pricing contracts, give technical product presentations, and close deals."
    },
    {
        "title": "Customer Success Manager",
        "department": "Sales",
        "required_skills": ["Customer Success", "Onboarding", "Relationship Management", "Retention", "SaaS"],
        "preferred_skills": ["Salesforce", "Conflict Resolution", "Data Analytics"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Onboard corporate clients, track system health metrics, manage contract renewals, and prevent churn."
    },
    {
        "title": "Account Manager",
        "department": "Sales",
        "required_skills": ["Client Relations", "Upselling", "Account Management", "CRM", "Negotiation"],
        "preferred_skills": ["Salesforce", "Excel", "Public Speaking"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Nurture client relationships, identify account expansion opportunities, and execute upgrades."
    },
    {
        "title": "Sales Director",
        "department": "Sales",
        "required_skills": ["Sales Management", "Leadership", "Sales Strategy", "Forecasting", "Budgeting"],
        "preferred_skills": ["Enterprise B2B", "CRM", "Mentorship"],
        "min_experience": 7,
        "min_education": "Bachelor's Degree",
        "description": "Lead the sales department, coordinate quota distribution, and forecast sales pipelines."
    },
    {
        "title": "Technical Account Manager",
        "department": "Customer Success",
        "required_skills": ["TAM", "APIs", "Troubleshooting", "SQL", "Technical Account Management"],
        "preferred_skills": ["Node.js", "AWS", "Jira"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Act as a technical bridge for enterprise accounts, diagnosing network integrations and DB calls."
    },
    {
        "title": "Business Development Manager",
        "department": "Sales",
        "required_skills": ["Business Development", "Partnerships", "Salesforce", "Strategic Planning", "Negotiation"],
        "preferred_skills": ["Contracting", "CRM", "Excel"],
        "min_experience": 4,
        "min_education": "Bachelor's Degree",
        "description": "Nurture strategic channel partners, draft partnership contract terms, and explore market segments."
    },
    {
        "title": "Inside Sales Specialist",
        "department": "Sales",
        "required_skills": ["Inside Sales", "CRM", "Email Outreach", "Salesforce", "Negotiation"],
        "preferred_skills": ["Cold Calling", "Product Demos"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Manage inbound sales requests, answer product feature queries, and negotiate sales contracts."
    },
    {
        "title": "Customer Onboarding Specialist",
        "department": "Customer Success",
        "required_skills": ["Onboarding", "Training", "Customer Support", "Project Management", "SaaS"],
        "preferred_skills": ["Figma", "Jira", "Technical Writing"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Guide customers through installation configuration configurations, run user classes, and resolve initial blockers."
    },
    {
        "title": "Sales Operations Analyst",
        "department": "Sales",
        "required_skills": ["SQL", "Salesforce", "Excel", "Data Analysis", "Reporting"],
        "preferred_skills": ["Tableau", "Python", "Sales Forecasting"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Build pipelines reports, configure automated triggers, and extract regional metrics."
    },

    # 8. HUMAN RESOURCES & OPERATIONS (10 roles)
    {
        "title": "HR Specialist",
        "department": "Human Resources",
        "required_skills": ["HR Generalist", "Employee Relations", "Onboarding", "Labor Law", "HRIS"],
        "preferred_skills": ["Workday", "Recruiting", "Conflict Resolution"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Oversee personnel onboarding, coordinate employee conflict resolutions, and maintain state regulatory compliance."
    },
    {
        "title": "Recruitment Specialist",
        "department": "Human Resources",
        "required_skills": ["Talent Acquisition", "Sourcing", "Interviews", "ATS", "LinkedIn Recruiter"],
        "preferred_skills": ["Negotiation", "Employer Branding"],
        "min_experience": 2,
        "min_education": "Bachelor's Degree",
        "description": "Source applicants, review resumes, conduct initial phone screenings, and manage ATS database pipelines."
    },
    {
        "title": "Recruiter Coordinator",
        "department": "Human Resources",
        "required_skills": ["Scheduling", "ATS", "Calendar Management", "Communications", "Onboarding"],
        "preferred_skills": ["Google Suite", "Excel"],
        "min_experience": 1,
        "min_education": "Associate's Degree",
        "description": "Coordinate candidate interview schedules, log feedback, and organize welcome packets."
    },
    {
        "title": "Talent Acquisition Manager",
        "department": "Human Resources",
        "required_skills": ["Talent Acquisition", "Leadership", "Recruiting", "Sourcing Strategy", "ATS"],
        "preferred_skills": ["Employer Branding", "Budgeting", "Metrics Tracking"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Define sourcing strategies, manage a team of recruiters, and audit hiring pipelines metrics."
    },
    {
        "title": "HR Manager",
        "department": "Human Resources",
        "required_skills": ["HR Generalist", "Leadership", "Labor Law", "Employee Relations", "HRIS"],
        "preferred_skills": ["Strategic Planning", "Workday", "Compensation Management"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Lead the HR department, design corporate policies, resolve complex disputes, and manage benefits."
    },
    {
        "title": "Operations Specialist",
        "department": "Operations",
        "required_skills": ["Operations", "Process Improvement", "Excel", "Data Entry", "Inventory Management"],
        "preferred_skills": ["SQL", "ERP Systems", "Logistics"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Maintain supply chains inventory, coordinate workflow scheduling, and enter operational logs."
    },
    {
        "title": "Operations Manager",
        "department": "Operations",
        "required_skills": ["Operations", "Leadership", "Budgeting", "Process Improvement", "Team Management"],
        "preferred_skills": ["Six Sigma", "Excel", "ERP"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Manage day-to-day facilities operations, design productivity metrics, and manage budgets."
    },
    {
        "title": "HRIS Analyst",
        "department": "Human Resources",
        "required_skills": ["HRIS", "Workday", "Reporting", "SQL", "Excel"],
        "preferred_skills": ["Python", "Tableau", "Data Integration"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Support the HR database integrations, write custom reports, and train employees on Workday."
    },
    {
        "title": "Compensation Analyst",
        "department": "Human Resources",
        "required_skills": ["Excel", "Compensation Analysis", "Reporting", "SQL", "Market Research"],
        "preferred_skills": ["Workday", "Job Evaluation", "Statistics"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Audit corporate pay structures, perform market benchmark studies, and evaluate job roles value."
    },
    {
        "title": "Office Manager",
        "department": "Operations",
        "required_skills": ["Office Administration", "Scheduling", "Communications", "Inventory", "Vendor Management"],
        "preferred_skills": ["Excel", "Event Planning"],
        "min_experience": 2,
        "min_education": "High School Diploma",
        "description": "Coordinate facilities maintenance, manage office supplies orders, and receive visiting clients."
    },

    # 9. FINANCE & ACCOUNTING (10 roles)
    {
        "title": "Staff Accountant",
        "department": "Finance",
        "required_skills": ["Accounting", "General Ledger", "Excel", "Reconciliation", "Tax"],
        "preferred_skills": ["QuickBooks", "SAP", "Auditing"],
        "min_experience": 2,
        "min_education": "Bachelor's Degree",
        "description": "Prepare month-end general ledger reconciliations, process tax files, and audit invoices."
    },
    {
        "title": "Financial Analyst",
        "department": "Finance",
        "required_skills": ["Financial Modeling", "Excel", "SQL", "Reporting", "Data Analysis"],
        "preferred_skills": ["Tableau", "VBA", "PowerBI"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Build forecasting models, analyze project budgets, and present financial summaries."
    },
    {
        "title": "Senior Accountant",
        "department": "Finance",
        "required_skills": ["Accounting", "General Ledger", "Excel", "Auditing", "Reporting"],
        "preferred_skills": ["CPA", "SAP", "Tax Compliance"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Supervise tax audits, coordinate corporate general ledger updates, and prepare balances."
    },
    {
        "title": "Accounts Payable Specialist",
        "department": "Finance",
        "required_skills": ["Accounting", "Invoicing", "Data Entry", "Excel", "Reconciliation"],
        "preferred_skills": ["QuickBooks", "ERP Systems"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Review vendor bills, execute accounts payable transfers, and reconcile ledger accounts."
    },
    {
        "title": "Accounts Receivable Specialist",
        "department": "Finance",
        "required_skills": ["Accounting", "Billing", "Excel", "Data Entry", "Customer Service"],
        "preferred_skills": ["QuickBooks", "Collections"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Generate invoices, process check payments, and track client billing logs."
    },
    {
        "title": "Finance Manager",
        "department": "Finance",
        "required_skills": ["Financial Management", "Leadership", "Budgeting", "Forecasting", "Excel"],
        "preferred_skills": ["CPA", "MBA", "SAP"],
        "min_experience": 6,
        "min_education": "Bachelor's Degree",
        "description": "Direct the finance department, manage corporate cashflow budgets, and audit financial models."
    },
    {
        "title": "Auditor",
        "department": "Finance",
        "required_skills": ["Auditing", "Internal Control", "Excel", "Reporting", "Compliance"],
        "preferred_skills": ["CPA", "CIA", "SOX"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Inspect corporate financials, audit internal security controls, and write audit report reviews."
    },
    {
        "title": "Tax Specialist",
        "department": "Finance",
        "required_skills": ["Tax Preparation", "Tax Compliance", "Tax Research", "Excel", "Accounting"],
        "preferred_skills": ["CPA", "Corporate Tax", "IRS Procedures"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "File tax forms, coordinate corporate tax research, and maintain state regulatory compliance."
    },
    {
        "title": "Investment Analyst",
        "department": "Finance",
        "required_skills": ["Financial Modeling", "Market Research", "Excel", "Data Analysis", "Due Diligence"],
        "preferred_skills": ["CFA", "Python", "SQL"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Analyze equity profiles, build cash flow projections models, and perform market risk studies."
    },
    {
        "title": "Treasury Specialist",
        "department": "Finance",
        "required_skills": ["Treasury Management", "Cash Management", "Excel", "Banking", "Reporting"],
        "preferred_skills": ["CTP", "Liquidity Analysis", "Risk Management"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Direct daily banking transactions, perform liquidity assessments, and manage foreign exchange risks."
    },

    # 10. CUSTOMER SUPPORT (10 roles)
    {
        "title": "Customer Support Representative",
        "department": "Customer Support",
        "required_skills": ["Customer Service", "Troubleshooting", "Zendesk", "Communication", "Ticketing Systems"],
        "preferred_skills": ["Excel", "Technical Support", "Live Chat"],
        "min_experience": 1,
        "min_education": "High School Diploma",
        "description": "Resolve inbound customer queries, log Zendesk tickets, and triage platform configuration bugs."
    },
    {
        "title": "Technical Support Engineer",
        "department": "Customer Support",
        "required_skills": ["Troubleshooting", "SQL", "APIs", "Linux", "Ticketing Systems"],
        "preferred_skills": ["Bash", "Postman", "AWS"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Investigate Tier-2 product bugs, query database logs, and test client API request blocks."
    },
    {
        "title": "Support Team Lead",
        "department": "Customer Support",
        "required_skills": ["Leadership", "Customer Support", "Zendesk", "KPI Tracking", "Escalations"],
        "preferred_skills": ["Training", "CRM", "Conflict Resolution"],
        "min_experience": 4,
        "min_education": "Associate's Degree",
        "description": "Manage support agents, oversee queue response time KPIs, and resolve client escalations."
    },
    {
        "title": "Customer Support Lead",
        "department": "Customer Support",
        "required_skills": ["Customer Service", "Leadership", "Ticketing Systems", "Quality Assurance", "Training"],
        "preferred_skills": ["Zendesk", "Conflict Resolution"],
        "min_experience": 4,
        "min_education": "Associate's Degree",
        "description": "Lead support agents, run onboarding classes, and audit ticket resolutions for compliance."
    },
    {
        "title": "Helpdesk Analyst",
        "department": "IT Operations",
        "required_skills": ["Helpdesk", "Windows OS", "Active Directory", "Hardware Troubleshooting", "Ticketing Systems"],
        "preferred_skills": ["Mac OS", "Office 365", "Network Configuration"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Support internal staff, configure workspace hardware, reset passwords in AD, and document IT requests."
    },
    {
        "title": "Service Desk Manager",
        "department": "IT Operations",
        "required_skills": ["ITIL", "Service Desk", "Team Management", "Asset Management", "Ticketing Systems"],
        "preferred_skills": ["SLA Management", "Agile", "Vendor Management"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Manage service desk teams, audit SLA resolution agreements, and coordinate assets tracking."
    },
    {
        "title": "Desktop Support Specialist",
        "department": "IT Operations",
        "required_skills": ["Hardware Troubleshooting", "Software Installation", "Windows OS", "Mac OS", "Mobile Devices"],
        "preferred_skills": ["Active Directory", "Network Cabling", "Printer Management"],
        "min_experience": 2,
        "min_education": "High School Diploma",
        "description": "Maintain laptop images, perform hardware swaps, set up networks printers, and deploy software."
    },
    {
        "title": "Customer Operations Specialist",
        "department": "Customer Support",
        "required_skills": ["Operations", "Zendesk", "Excel", "Reporting", "Process Improvement"],
        "preferred_skills": ["SQL", "SaaS Basics", "Agile"],
        "min_experience": 3,
        "min_education": "Associate's Degree",
        "description": "Monitor support queues logs, write system updates scripts, and coordinate workflow revisions."
    },
    {
        "title": "Technical Support Lead",
        "department": "Customer Support",
        "required_skills": ["Troubleshooting", "Leadership", "APIs", "SQL", "Jira"],
        "preferred_skills": ["Scripting", "Docker", "SLA Management"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Lead Tier-2 technical support engineering groups, assign ticket escalations, and review SLA targets."
    },
    {
        "title": "Inbound Support Agent",
        "department": "Customer Support",
        "required_skills": ["Customer Service", "Phone Support", "Live Chat", "Ticketing Systems", "Data Entry"],
        "preferred_skills": ["Speed Typing", "Active Listening"],
        "min_experience": 1,
        "min_education": "High School Diploma",
        "description": "Field customer phone calls, type live chat replies, and enter ticket updates."
    },

    # 11. LEGAL & COMPLIANCE (10 roles)
    {
        "title": "Legal Assistant",
        "department": "Legal",
        "required_skills": ["Legal Research", "Document Drafting", "Calendar Management", "Filing", "Contracting"],
        "preferred_skills": ["Corporate Law", "Excel", "Litigation Support"],
        "min_experience": 2,
        "min_education": "Associate's Degree",
        "description": "Organize litigation files, draft standard agreements, and coordinate attorney calendar dates."
    },
    {
        "title": "Compliance Specialist",
        "department": "Legal",
        "required_skills": ["Compliance", "Auditing", "Policy Research", "Reporting", "Risk Management"],
        "preferred_skills": ["SOX", "GDPR", "Internal Audit"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Audit regulatory files compliance, draft policy briefings, and evaluate internal control risks."
    },
    {
        "title": "Contract Specialist",
        "department": "Legal",
        "required_skills": ["Contract Administration", "Negotiation", "Legal Review", "Drafting", "Document Management"],
        "preferred_skills": ["NDAs", "SaaS Contracts", "Corporate Law"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Administer NDAs, review customer sales agreement contracts, and track contract milestones."
    },
    {
        "title": "General Counsel",
        "department": "Legal",
        "required_skills": ["Corporate Law", "Legal Strategy", "Risk Management", "Litigation", "Contract Negotiation"],
        "preferred_skills": ["JD degree", "Bar Association Member", "Corporate Governance"],
        "min_experience": 8,
        "min_education": "Juris Doctor",
        "description": "Oversee corporate legal affairs, supervise outside counsels, and advise board members on risk."
    },
    {
        "title": "Risk Manager",
        "department": "Legal",
        "required_skills": ["Risk Assessment", "Compliance", "Internal Control", "Auditing", "Reporting"],
        "preferred_skills": ["Insurance Management", "Finance Basics", "Risk Modeling"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Perform corporate operational risk mapping studies, audit insurance limits, and draft compliance reviews."
    },
    {
        "title": "Privacy Officer",
        "department": "Legal",
        "required_skills": ["GDPR", "Data Privacy", "Compliance", "Auditing", "Security Policies"],
        "preferred_skills": ["CIPP", "ISO 27001", "Information Security"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Coordinate GDPR compliance programs, draft cookies and privacy policies, and inspect data repositories."
    },
    {
        "title": "Compliance Manager",
        "department": "Legal",
        "required_skills": ["Compliance", "Leadership", "Policy Development", "Auditing", "Regulatory Research"],
        "preferred_skills": ["SOX", "GDPR", "Risk Assessment"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Lead the compliance auditing department, draft corporate policies, and coordinate regulatory checks."
    },
    {
        "title": "Contract Manager",
        "department": "Legal",
        "required_skills": ["Contract Administration", "Contract Negotiation", "Legal Review", "Team Management", "Risk Management"],
        "preferred_skills": ["SaaS Agreements", "Procurement", "Salesforce"],
        "min_experience": 5,
        "min_education": "Bachelor's Degree",
        "description": "Supervise contract administrators, negotiate partner service Level agreements, and resolve terms disputes."
    },
    {
        "title": "Regulatory Analyst",
        "department": "Legal",
        "required_skills": ["Regulatory Research", "Policy Analysis", "Reporting", "Compliance", "Data Gathering"],
        "preferred_skills": ["Legal Writing", "Excel", "Finance"],
        "min_experience": 3,
        "min_education": "Bachelor's Degree",
        "description": "Monitor regional regulatory updates, analyze code change requirements, and write compliance summaries."
    },
    {
        "title": "Legal Counsel",
        "department": "Legal",
        "required_skills": ["Corporate Law", "Contract Drafting", "Legal Research", "Risk Management", "Negotiation"],
        "preferred_skills": ["JD degree", "Bar Association Member", "SaaS Deals"],
        "min_experience": 5,
        "min_education": "Juris Doctor",
        "description": "Draft client licensing contracts, evaluate intellectual property filings, and research legal matters."
    }
]

def main():
    jobs_dir = "hiring_assistant/data/jobs"
    os.makedirs(jobs_dir, exist_ok=True)
    
    print(f"Generating {len(job_profiles)} jobs in {jobs_dir}...")
    
    for i, profile in enumerate(job_profiles):
        # Format the title into a clean filename: e.g. "Frontend Engineer" -> "frontend_engineer.json"
        safe_title = profile["title"].lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "_")
        filename = f"{safe_title}.json"
        filepath = os.path.join(jobs_dir, filename)
        
        # Write to JSON file
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2, ensure_ascii=False)
            
    print("Generation complete!")

if __name__ == "__main__":
    main()
