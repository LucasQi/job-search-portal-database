-- 1. Salary ranges for industries with at least two postings
SELECT
    i.IndustryName,
    COUNT(j.JobID)           AS JobCount,
    ROUND(AVG(j.Salary), 2)  AS AvgSalary,
    ROUND(MIN(j.Salary), 2)  AS MinSalary,
    ROUND(MAX(j.Salary), 2)  AS MaxSalary
FROM Industry i
JOIN Company  co ON i.IndustryID = co.IndustryID
JOIN Employer e  ON co.CompanyID = e.CompanyID
JOIN Job      j  ON e.EmployerID = j.EmployerID
GROUP BY i.IndustryID, i.IndustryName
HAVING COUNT(j.JobID) >= 2
ORDER BY AvgSalary DESC, i.IndustryName;

-- 2. Candidates with no submitted applications
SELECT
    c.CandidateID,
    c.FirstName || ' ' || c.LastName AS CandidateName,
    c.Qualification,
    c.Email
FROM Candidate c
LEFT JOIN SubmittedApplications a ON c.CandidateID = a.CandidateID
WHERE a.ApplicationID IS NULL
ORDER BY c.LastName, c.CandidateID;

-- 3. Acceptance rates for candidates with multiple submissions
SELECT
    c.FirstName || ' ' || c.LastName AS CandidateName,
    c.Qualification,
    COUNT(a.ApplicationID) AS TotalApplications,
    SUM(CASE WHEN a.Status = 'Accepted'     THEN 1 ELSE 0 END) AS Accepted,
    SUM(CASE WHEN a.Status = 'Rejected'     THEN 1 ELSE 0 END) AS Rejected,
    SUM(CASE WHEN a.Status = 'Under Review' THEN 1 ELSE 0 END) AS UnderReview,
    ROUND(100.0 * SUM(CASE WHEN a.Status = 'Accepted' THEN 1 ELSE 0 END)
          / COUNT(a.ApplicationID), 2) AS PersonalAcceptanceRatePct
FROM Candidate c
JOIN SubmittedApplications a ON c.CandidateID = a.CandidateID
GROUP BY c.CandidateID
HAVING COUNT(a.ApplicationID) > 1
ORDER BY PersonalAcceptanceRatePct DESC, TotalApplications DESC, c.CandidateID;

-- 4. Jobs with no submitted applications
SELECT
    j.JobID, j.Title, j.JobType, j.Salary, j.Location, j.PostedDate,
    co.CompanyName,
    e.FirstName || ' ' || e.LastName AS RecruiterName
FROM Job j
JOIN Employer e ON j.EmployerID = e.EmployerID
JOIN Company co ON e.CompanyID = co.CompanyID
LEFT JOIN SubmittedApplications a ON j.JobID = a.JobID
WHERE a.ApplicationID IS NULL
ORDER BY j.PostedDate, j.JobID;

-- 5. Acceptance rates for companies that received submissions
SELECT
    co.CompanyName,
    COUNT(*) AS TotalApplications,
    SUM(CASE WHEN a.Status = 'Accepted' THEN 1 ELSE 0 END) AS Accepted,
    SUM(CASE WHEN a.Status = 'Rejected' THEN 1 ELSE 0 END) AS Rejected,
    ROUND(100.0 * SUM(CASE WHEN a.Status = 'Accepted' THEN 1 ELSE 0 END)
          / COUNT(*), 2) AS AcceptanceRatePct
FROM SubmittedApplications a
JOIN Job j ON a.JobID = j.JobID
JOIN Employer e ON j.EmployerID = e.EmployerID
JOIN Company co ON e.CompanyID = co.CompanyID
GROUP BY co.CompanyID, co.CompanyName
ORDER BY AcceptanceRatePct DESC, co.CompanyName, co.CompanyID;

-- 6. Candidate count and experience for every skill
SELECT
    s.Name AS SkillName,
    COUNT(cs.CandidateID) AS CandidateCount,
    ROUND(AVG(cs.ExperienceYears), 1) AS AvgExperienceYears
FROM Skill s
LEFT JOIN CandidateSkills cs ON s.SkillID = cs.SkillID
GROUP BY s.SkillID, s.Name
ORDER BY CandidateCount DESC, s.Name;

-- 7. Recruiting scorecard for every company
SELECT
    co.CompanyName,
    i.IndustryName,
    COUNT(DISTINCT e.EmployerID) AS NumRecruiters,
    COUNT(DISTINCT j.JobID) AS NumJobsPosted,
    COUNT(a.ApplicationID) AS NumApplicationsReceived,
    ROUND(1.0 * COUNT(a.ApplicationID) / NULLIF(COUNT(DISTINCT j.JobID), 0), 1) AS AvgAppsPerJob
FROM Company co
JOIN Industry i ON co.IndustryID = i.IndustryID
LEFT JOIN Employer e ON co.CompanyID = e.CompanyID
LEFT JOIN Job j ON e.EmployerID = j.EmployerID
LEFT JOIN SubmittedApplications a ON j.JobID = a.JobID
GROUP BY co.CompanyID
ORDER BY NumApplicationsReceived DESC, co.CompanyName, co.CompanyID;

-- 8. Cover-letter coverage by job
SELECT
    j.Title, j.Location, j.Salary, co.CompanyName, j.PostedDate,
    COUNT(a.ApplicationID) AS TotalApplicants,
    COUNT(NULLIF(TRIM(a.CoverLetter, char(9,10,11,12,13,32,160)), '')) AS WithCoverLetter,
    COUNT(a.ApplicationID) - COUNT(NULLIF(TRIM(a.CoverLetter, char(9,10,11,12,13,32,160)), '')) AS WithoutCoverLetter
FROM Job j
JOIN Employer e ON j.EmployerID = e.EmployerID
JOIN Company co ON e.CompanyID = co.CompanyID
LEFT JOIN SubmittedApplications a ON j.JobID = a.JobID
GROUP BY j.JobID
ORDER BY TotalApplicants DESC, j.JobID;

-- 9. Submissions to jobs paying above the average posted salary
SELECT
    c.FirstName || ' ' || c.LastName AS CandidateName,
    c.Qualification,
    j.Title AS JobTitle,
    j.Salary,
    a.Status
FROM SubmittedApplications a
JOIN Candidate c ON a.CandidateID = c.CandidateID
JOIN Job j ON a.JobID = j.JobID
WHERE j.Salary > (SELECT AVG(Salary) FROM Job)
ORDER BY j.Salary DESC, a.ApplicationID;

-- 10. Full application pipeline including drafts
SELECT
    a.ApplicationID, a.Status, a.AppliedAt,
    c.FirstName || ' ' || c.LastName AS Candidate,
    c.Qualification, j.Title AS JobTitle, j.JobType, j.Salary, j.Location,
    e.FirstName || ' ' || e.LastName AS RecruiterName,
    co.CompanyName, i.IndustryName
FROM Applications a
JOIN Candidate c ON a.CandidateID = c.CandidateID
JOIN Job j ON a.JobID = j.JobID
JOIN Employer e ON j.EmployerID = e.EmployerID
JOIN Company co ON e.CompanyID = co.CompanyID
JOIN Industry i ON co.IndustryID = i.IndustryID
ORDER BY a.AppliedAt DESC, co.CompanyName, a.ApplicationID;
