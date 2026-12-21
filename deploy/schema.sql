BEGIN;
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
CREATE SCHEMA documind;
REVOKE ALL ON SCHEMA documind FROM PUBLIC, anon, authenticated;
SET LOCAL search_path = documind, pg_catalog;
CREATE TABLE ml_model_versions (
	version VARCHAR NOT NULL,
	metrics JSON NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (version)
);
CREATE INDEX ix_ml_model_versions_created_at ON ml_model_versions (created_at);
CREATE TABLE users (
	email VARCHAR NOT NULL,
	name VARCHAR NOT NULL,
	password VARCHAR NOT NULL,
	admin BOOLEAN NOT NULL,
	active BOOLEAN NOT NULL,
	epoch INTEGER NOT NULL,
	ocr BOOLEAN NOT NULL,
	summarize BOOLEAN NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (email)
);
CREATE INDEX ix_users_created_at ON users (created_at);
CREATE TABLE ai_usage_logs (
	user_id VARCHAR NOT NULL,
	action VARCHAR NOT NULL,
	provider VARCHAR NOT NULL,
	tokens INTEGER,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_ai_usage_logs_created_at ON ai_usage_logs (created_at);
CREATE INDEX ix_ai_usage_logs_user_id ON ai_usage_logs (user_id);
CREATE TABLE audit_logs (
	user_id VARCHAR NOT NULL,
	action VARCHAR NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);
CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);
CREATE TABLE conversations (
	user_id VARCHAR NOT NULL,
	title VARCHAR NOT NULL,
	selection JSON NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_conversations_created_at ON conversations (created_at);
CREATE INDEX ix_conversations_user_id ON conversations (user_id);
CREATE TABLE documents (
	user_id VARCHAR NOT NULL,
	name VARCHAR NOT NULL,
	ext VARCHAR NOT NULL,
	size INTEGER NOT NULL,
	status VARCHAR NOT NULL,
	category VARCHAR,
	pages INTEGER NOT NULL,
	summary VARCHAR,
	error VARCHAR,
	seconds FLOAT,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CHECK (status in ('Uploaded','Queued','Processing','Completed','Failed','Deleting')),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_documents_category ON documents (category);
CREATE INDEX ix_documents_created_at ON documents (created_at);
CREATE INDEX ix_documents_status ON documents (status);
CREATE INDEX ix_documents_user_id ON documents (user_id);
CREATE TABLE refresh_tokens (
	user_id VARCHAR NOT NULL,
	digest VARCHAR NOT NULL,
	kind VARCHAR NOT NULL,
	expires TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	revoked BOOLEAN NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	UNIQUE (digest)
);
CREATE INDEX ix_refresh_tokens_created_at ON refresh_tokens (created_at);
CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);
CREATE TABLE document_classifications (
	doc_id VARCHAR NOT NULL,
	model_id VARCHAR NOT NULL,
	label VARCHAR NOT NULL,
	score FLOAT NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(doc_id) REFERENCES documents (id) ON DELETE CASCADE,
	FOREIGN KEY(model_id) REFERENCES ml_model_versions (id)
);
CREATE INDEX ix_document_classifications_created_at ON document_classifications (created_at);
CREATE UNIQUE INDEX ix_document_classifications_doc_id ON document_classifications (doc_id);
CREATE TABLE document_pages (
	doc_id VARCHAR NOT NULL,
	number INTEGER NOT NULL,
	text VARCHAR NOT NULL,
	ocr BOOLEAN NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (doc_id, number),
	FOREIGN KEY(doc_id) REFERENCES documents (id) ON DELETE CASCADE
);
CREATE INDEX ix_document_pages_created_at ON document_pages (created_at);
CREATE INDEX ix_document_pages_doc_id ON document_pages (doc_id);
CREATE TABLE document_processing_jobs (
	doc_id VARCHAR NOT NULL,
	status VARCHAR NOT NULL,
	detail VARCHAR NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(doc_id) REFERENCES documents (id) ON DELETE CASCADE
);
CREATE INDEX ix_document_processing_jobs_created_at ON document_processing_jobs (created_at);
CREATE INDEX ix_document_processing_jobs_doc_id ON document_processing_jobs (doc_id);
CREATE TABLE extracted_data (
	doc_id VARCHAR NOT NULL,
	values JSON NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(doc_id) REFERENCES documents (id) ON DELETE CASCADE
);
CREATE INDEX ix_extracted_data_created_at ON extracted_data (created_at);
CREATE UNIQUE INDEX ix_extracted_data_doc_id ON extracted_data (doc_id);
CREATE TABLE messages (
	chat_id VARCHAR NOT NULL,
	role VARCHAR NOT NULL,
	text VARCHAR NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(chat_id) REFERENCES conversations (id) ON DELETE CASCADE
);
CREATE INDEX ix_messages_chat_id ON messages (chat_id);
CREATE INDEX ix_messages_created_at ON messages (created_at);
CREATE TABLE document_chunks (
	page_id VARCHAR NOT NULL,
	text VARCHAR NOT NULL,
	position INTEGER NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(page_id) REFERENCES document_pages (id) ON DELETE CASCADE
);
CREATE INDEX ix_document_chunks_created_at ON document_chunks (created_at);
CREATE INDEX ix_document_chunks_page_id ON document_chunks (page_id);
CREATE TABLE message_citations (
	message_id VARCHAR NOT NULL,
	chunk_id VARCHAR NOT NULL,
	number INTEGER NOT NULL,
	excerpt VARCHAR NOT NULL,
	id VARCHAR NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(message_id) REFERENCES messages (id) ON DELETE CASCADE,
	FOREIGN KEY(chunk_id) REFERENCES document_chunks (id) ON DELETE CASCADE
);
CREATE INDEX ix_message_citations_chunk_id ON message_citations (chunk_id);
CREATE INDEX ix_message_citations_created_at ON message_citations (created_at);
CREATE INDEX ix_message_citations_message_id ON message_citations (message_id);

CREATE TABLE documind.vectors (
    chunk_id varchar PRIMARY KEY REFERENCES documind.document_chunks(id) ON DELETE CASCADE,
    embedding extensions.vector(384) NOT NULL
);
REVOKE ALL ON ALL TABLES IN SCHEMA documind FROM PUBLIC, anon, authenticated;
INSERT INTO storage.buckets (id,name,public,file_size_limit)
VALUES ('documind','documind',false,5000000);
COMMIT;
