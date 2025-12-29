# Continuum Agent

Processa EPUBs para o formato Continuum (JSON + Audio + Sync).

## O que o Agent faz

1. **Extrai** conteudo do EPUB (capitulos, paragrafos, metadata)
2. **Pagina** em reading pages (max 5 paragrafos OU 300 palavras)
3. **Gera audio** com Piper TTS (GPU)
4. **Sincroniza** texto e audio com AENEAS
5. **Empacota** em ZIP no formato Continuum
6. **Envia** pro Continuum Server

## Quick Start

```bash
# Build
docker compose build

# Run
docker compose up -d

# Acesse
http://localhost:8001
```

## UI

- Upload EPUB via drag & drop
- Editar metadata (titulo, autor)
- Selecionar capitulos para audio
- Configurar TTS (voz, GPU)
- Preview X4 (simulacao e-reader)
- Baixar ZIP ou enviar pro Server

## Estrutura de Output

```
livro-abc123.zip/
â”œâ”€â”€ meta.json
â”œâ”€â”€ progress.json
â”œâ”€â”€ sync.json
â”œâ”€â”€ cover.jpg
â”œâ”€â”€ pages/
â”‚   â”œâ”€â”€ 0.json
â”‚   â”œâ”€â”€ 1.json
â”‚   â””â”€â”€ ...
â””â”€â”€ audio/
    â””â”€â”€ full.mp3
```

## Requisitos

- Docker com GPU NVIDIA (para TTS rapido)
- Modelo Piper em `models/` (baixe de https://github.com/rhasspy/piper#voices)

## API

| Endpoint | Descricao |
|----------|-----------|
| POST /api/upload | Upload EPUB |
| POST /api/process | Iniciar processamento |
| GET /api/status/{job_id} | Status do job |
| GET /api/download/{job_id} | Baixar ZIP |
| POST /api/send-to-server/{job_id} | Enviar pro Server |
| GET /api/x4-preview/{book_id}/{page} | Preview X4 |

## Licenca

MIT
