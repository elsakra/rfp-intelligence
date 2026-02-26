-- RPC function for pgvector similarity search on opportunities
create or replace function match_opportunities(
    query_embedding vector(1536),
    match_count int default 20
)
returns table (
    id bigint,
    company_id bigint,
    title text,
    summary text,
    event_type text,
    categories text[],
    geography text,
    due_date date,
    posted_date date,
    source_url text,
    access_mode text,
    status text,
    ai_confidence real,
    created_at timestamptz,
    similarity float
)
language plpgsql
as $$
begin
    return query
    select
        o.id,
        o.company_id,
        o.title,
        o.summary,
        o.event_type::text,
        o.categories,
        o.geography,
        o.due_date,
        o.posted_date,
        o.source_url,
        o.access_mode::text,
        o.status::text,
        o.ai_confidence,
        o.created_at,
        1 - (o.embedding <=> query_embedding) as similarity
    from opportunities o
    where o.status = 'active'
      and o.embedding is not null
    order by o.embedding <=> query_embedding
    limit match_count;
end;
$$;
