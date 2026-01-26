-- Properties table
CREATE TABLE IF NOT EXISTS properties (
    id VARCHAR(255) PRIMARY KEY,
    portal VARCHAR(50) NOT NULL,
    url TEXT NOT NULL,
    address TEXT,
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Property images table
CREATE TABLE IF NOT EXISTS property_images (
    id VARCHAR(255) PRIMARY KEY,
    property_id VARCHAR(255) REFERENCES properties(id) ON DELETE CASCADE,
    storage_path TEXT NOT NULL,
    original_url TEXT,
    is_floor_plan BOOLEAN DEFAULT FALSE,
    confidence_score FLOAT,
    classification_method VARCHAR(50),
    ocr_text TEXT,
    classified_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_images_property_id ON property_images(property_id);
CREATE INDEX IF NOT EXISTS idx_images_is_floor_plan ON property_images(is_floor_plan);
CREATE INDEX IF NOT EXISTS idx_properties_portal ON properties(portal);
CREATE INDEX IF NOT EXISTS idx_properties_scraped_at ON properties(scraped_at);
