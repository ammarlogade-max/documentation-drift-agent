-- Documents Table
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    content TEXT NOT NULL,
    file_type VARCHAR(10) DEFAULT 'markdown',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100) DEFAULT 'system',
    is_active BOOLEAN DEFAULT 1,
    INDEX idx_title (title),
    INDEX idx_category (category),
    INDEX idx_created_at (created_at)
);

-- Document Versions Table
CREATE TABLE IF NOT EXISTS doc_versions (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    version_number INTEGER NOT NULL,
    previous_content TEXT NOT NULL,
    change_summary VARCHAR(500),
    changed_by VARCHAR(100),
    approved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    INDEX idx_document_id (document_id)
);

-- Updates Table
CREATE TABLE IF NOT EXISTS updates (
    id TEXT PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    source_id VARCHAR(255),
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    feature_area VARCHAR(100),
    impact_level VARCHAR(20) DEFAULT 'medium',
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed BOOLEAN DEFAULT 0,
    metadata JSON,
    INDEX idx_source (source),
    INDEX idx_scanned_at (scanned_at),
    INDEX idx_processed (processed)
);

-- Drift Scores Table
CREATE TABLE IF NOT EXISTS drift_scores (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    update_id TEXT NOT NULL,
    semantic_similarity FLOAT DEFAULT 0.0,
    keyword_match_score FLOAT DEFAULT 0.0,
    recency_score FLOAT DEFAULT 0.0,
    overall_drift_score FLOAT NOT NULL,
    drift_level VARCHAR(20) NOT NULL,
    confidence FLOAT DEFAULT 0.0,
    flagged_sections JSON DEFAULT '[]',
    suggested_rewrite TEXT,
    rewrite_status VARCHAR(20) DEFAULT 'pending',
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    analyzed_by VARCHAR(100) DEFAULT 'ai_agent',
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    FOREIGN KEY (update_id) REFERENCES updates(id) ON DELETE CASCADE,
    INDEX idx_document_id (document_id),
    INDEX idx_drift_score (overall_drift_score),
    INDEX idx_drift_level (drift_level),
    INDEX idx_analyzed_at (analyzed_at)
);

-- Approvals Table
CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    drift_score_id TEXT NOT NULL UNIQUE,
    status VARCHAR(20) DEFAULT 'pending',
    approved_by VARCHAR(100),
    approval_comment TEXT,
    approved_at TIMESTAMP,
    scheduled_for TIMESTAMP,
    deployed BOOLEAN DEFAULT 0,
    FOREIGN KEY (drift_score_id) REFERENCES drift_scores(id) ON DELETE CASCADE,
    INDEX idx_status (status)
);

-- Vector Embeddings Table
CREATE TABLE IF NOT EXISTS vector_embeddings (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_index INTEGER,
    embedding_model VARCHAR(50) DEFAULT 'chroma_default',
    chroma_id VARCHAR(255) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    INDEX idx_document_id (document_id)
);
