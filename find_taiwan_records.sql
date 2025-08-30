-- Query to find Taiwan FDA records
SELECT * FROM source.medical_guidelines 
WHERE country = 'Taiwan' AND agency = 'FDA' 
ORDER BY id DESC;

-- Alternative query to see recent records
SELECT * FROM source.medical_guidelines 
WHERE created_at >= '2025-08-30'
ORDER BY created_at DESC;

-- Query to see records with specific IDs (where Taiwan records are)
SELECT * FROM source.medical_guidelines 
WHERE id BETWEEN 2036 AND 2077
ORDER BY id;

-- Quick count to verify
SELECT 
    country,
    agency,
    COUNT(*) as record_count
FROM source.medical_guidelines 
GROUP BY country, agency
ORDER BY record_count DESC;
