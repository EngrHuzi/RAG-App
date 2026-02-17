"""Chainlit chat UI application for RAG."""
import asyncio
import os
from datetime import datetime
from typing import Any

import chainlit as cl

# Add app directory to path
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import get_settings

settings = get_settings()

# API URL configuration
API_URL = os.getenv("API_URL", "http://localhost:8001")


@cl.on_chat_start
async def on_chat_start() -> None:
    """Initialize chat session."""
    # Send welcome message with rich formatting
    welcome_message = f"""
# 🤖 {settings.app_name}

Welcome! I'm your AI assistant powered by **Gemini 2.5 Flash**. I can help you explore and understand your documents with intelligent search and retrieval.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📄 **Upload** | Upload PDF, DOCX, or TXT documents |
| 🔍 **Semantic Search** | Find relevant information using AI |
| 💬 **Chat** | Ask questions and get cited answers |
| 📚 **Sources** | See exact source passages for verification |
| ⚡ **Fast** | Powered by Chroma vector database |

---

## 🚀 Getting Started

1. **Upload a document** using the button below
2. **Ask questions** about your document
3. **Review sources** to verify information

---

**Ready to explore?** Upload a document and start asking questions! 🎉
    """

    await cl.Message(content=welcome_message).send()

    # Initialize session state
    cl.user_session.set("documents", [])
    cl.user_session.set("query_count", 0)
    cl.user_session.set("total_queries", 0)

    # Setup action buttons
    await setup_actions()


@cl.on_settings_update
async def on_settings_update(settings: dict[str, Any]) -> None:
    """Handle settings updates."""
    await cl.Message(content=f"✅ Settings updated: {settings}").send()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    """Handle incoming messages with streaming support."""
    # Update query count
    query_count = cl.user_session.get("query_count", 0) + 1
    total_queries = cl.user_session.get("total_queries", 0) + 1
    cl.user_session.set("query_count", query_count)
    cl.user_session.set("total_queries", total_queries)

    # Create thinking step
    async with cl.Step(
        name="searching",
        type="run",
        show_input="Query",
        language="text",
    ) as step:
        step.input = message.content
        step.output = f"🔍 Searching through your documents...\n\nQuery: {message.content}"

        try:
            # Call API with streaming
            import httpx

            query_request = {
                "query": message.content,
                "stream": False,  # We'll use non-streaming for now
                "top_k": 5,
            }

            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{API_URL}/api/v1/query",
                    json=query_request,
                )
                response.raise_for_status()
                result = response.json()

            # Update step
            step.output = f"✅ Found relevant information!\n\nGenerating response..."

            # Extract answer and sources
            answer = result.get("answer", "Sorry, I couldn't generate an answer.")
            sources = result.get("sources", [])

            # Format sources for display
            source_elements = []
            source_list = []

            if sources:
                # Create source list
                for i, src in enumerate(sources[:5], 1):  # Limit to 5 sources
                    metadata = src.get("metadata", {})
                    filename = metadata.get("filename", f"Source {i}")
                    score = src.get("score", 0.0)

                    # Format source reference
                    source_ref = f"**Source {i}:** {filename}"
                    if score > 0:
                        source_ref += f" (Relevance: {score:.2%})"

                    source_list.append(source_ref)

                    # Create expandable text element for each source
                    content_preview = src.get("content", "")
                    if len(content_preview) > 800:
                        content_preview = content_preview[:800] + "..."

                    source_elements.append(
                        cl.Text(
                            name=f"📄 Source {i}: {filename}",
                            content=f"**File:** {filename}\n**Relevance:** {score:.2%}\n\n**Content:**\n{content_preview}",
                            display="side",
                        )
                    )

            # Build final response
            response_text = f"## 📝 Answer\n\n{answer}\n\n"

            if source_list:
                response_text += f"## 📚 Sources\n\n"
                response_text += "\n".join([f"{i}. {ref}" for i, ref in enumerate(source_list, 1)])
                response_text += f"\n\n*Click on the source files in the sidebar to view the full content*"

            # Add query metadata
            response_text += f"\n\n---\n*Query #{total_queries} • {datetime.now().strftime('%H:%M')}*"

            # Send response with sources
            await cl.Message(
                content=response_text,
                elements=source_elements,
            ).send()

        except httpx.HTTPStatusError as e:
            error_msg = f"❌ **API Error**\n\nStatus: {e.response.status_code}\n\n"
            try:
                error_detail = e.response.json()
                error_msg += f"Details: {error_detail.get('detail', str(e))}"
            except:
                error_msg += f"Details: {str(e)}"
            await cl.Message(content=error_msg).send()

        except httpx.RequestError as e:
            await cl.Message(
                content=f"❌ **Connection Error**\n\nCould not reach the API server.\n\n**Error:** {str(e)}\n\n**Please ensure the API is running at:** {API_URL}"
            ).send()

        except Exception as e:
            await cl.Message(
                content=f"❌ **Unexpected Error**\n\n{str(e)}"
            ).send()


@cl.on_chat_resume
async def on_chat_resume() -> None:
    """Resume chat session."""
    query_count = cl.user_session.get("total_queries", 0)
    await cl.Message(
        content=f"### 👋 Welcome Back!\n\nYou've asked {query_count} question{'s' if query_count != 1 else ''} so far.\n\nContinue exploring your documents!"
    ).send()


# Document upload functionality
async def handle_file_upload(files: list[cl.File]) -> str:
    """Handle document upload from Chainlit."""
    results = []
    successful = 0
    failed = 0

    for file in files:
        try:
            # Prepare multipart upload
            import httpx

            files_data = {
                "file": (file.name, file.content, file.mime or "application/octet-stream")
            }

            # Upload to API
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    f"{API_URL}/api/v1/documents/upload",
                    files=files_data,
                )
                response.raise_for_status()
                result = response.json()

            successful += 1
            chunks = result.get("chunk_count", 0)
            results.append(
                f"✅ **{file.name}**\n   - Size: {len(file.content) / 1024:.1f} KB\n   - Chunks: {chunks}"
            )

        except httpx.HTTPStatusError as e:
            failed += 1
            try:
                error_detail = e.response.json()
                error_msg = error_detail.get("detail", str(e))
            except:
                error_msg = str(e)
            results.append(f"❌ **{file.name}**\n   - Error: {error_msg}")

        except Exception as e:
            failed += 1
            results.append(f"❌ **{file.name}**\n   - Error: {str(e)}")

    # Format summary
    summary = f"## 📤 Upload Summary\n\n"
    summary += f"✅ Successfully uploaded: **{successful}** file{'s' if successful != 1 else ''}\n"
    if failed > 0:
        summary += f"❌ Failed: **{failed}** file{'s' if failed != 1 else ''}\n\n"
    else:
        summary += "\n"

    if successful > 0:
        summary += "### Uploaded Files\n\n" + "\n\n".join(results)

    return summary


# Action buttons and setup
async def setup_actions():
    """Setup all action buttons."""

    # List documents action
    @cl.action_callback("list_documents")
    async def list_documents(action: cl.Action) -> None:
        """List all uploaded documents."""
        try:
            import httpx

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(f"{API_URL}/api/v1/documents")
                response.raise_for_status()
                result = response.json()

            documents = result.get("documents", [])

            if not documents:
                await cl.Message(
                    content="## 📚 Document Library\n\nNo documents uploaded yet.\n\nUpload your first document to get started!"
                ).send()
                return

            # Format document list
            doc_list = f"## 📚 Document Library\n\n**Total Documents:** {len(documents)}\n\n"

            for doc in documents:
                filename = doc.get("filename", "Unknown")
                file_type = doc.get("file_type", "")
                size_kb = doc.get("file_size", 0) / 1024
                chunks = doc.get("chunk_count", 0)
                created = doc.get("created_at", "N/A")

                doc_list += f"### 📄 {filename}\n"
                doc_list += f"- **Type:** {file_type}\n"
                doc_list += f"- **Size:** {size_kb:.1f} KB\n"
                doc_list += f"- **Chunks:** {chunks}\n"
                doc_list += f"- **Uploaded:** {created}\n\n"

            await cl.Message(content=doc_list).send()

        except Exception as e:
            await cl.Message(
                content=f"❌ **Error listing documents**\n\n{str(e)}"
            ).send()

    # Upload document action
    @cl.action_callback("upload_document")
    async def upload_document_action(action: cl.Action) -> None:
        """Handle document upload button."""
        # Display file picker
        files = await cl.AskFileMessage(
            content="📤 Select one or more documents to upload (PDF, DOCX, TXT)",
            accept=["text/plain", "application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
            max_size_mb=20,
            max_files=10,
        ).send()

        if files:
            result = await handle_file_upload(files)
            await cl.Message(content=result).send()

        else:
            await cl.Message(content="❌ No files selected.").send()

    # Clear history action
    @cl.action_callback("clear_history")
    async def clear_history(action: cl.Action) -> None:
        """Clear chat history."""
        cl.user_session.set("query_count", 0)
        await cl.Message(
            content="### 🗑️ Chat Cleared\n\nYour chat history has been cleared.\n\nFeel free to ask new questions!"
        ).send()

    # System info action
    @cl.action_callback("system_info")
    async def system_info(action: cl.Action) -> None:
        """Show system information."""
        info = f"""## ⚙️ System Information

### Configuration
- **LLM:** {settings.llm_model}
- **Embeddings:** {settings.embedding_model}
- **Vector Dimension:** {settings.vector_dimension}
- **Top K Results:** {settings.top_k}
- **Chunk Size:** {settings.chunk_size}
- **Chunk Overlap:** {settings.chunk_overlap}

### Database
- **Vector Store:** Chroma
- **Storage:** {settings.chroma_persist_directory}

### Session Stats
- **Queries This Session:** {cl.user_session.get('total_queries', 0)}
- **API Endpoint:** {API_URL}
        """
        await cl.Message(content=info).send()

    # Send action buttons
    actions = [
        cl.Action(
            name="upload_document",
            label="📤 Upload Document",
            description="Upload PDF, DOCX, or TXT files",
            icon="upload",
            payload={},
        ),
        cl.Action(
            name="list_documents",
            label="📚 View Documents",
            description="See all uploaded documents",
            icon="document",
            payload={},
        ),
        cl.Action(
            name="system_info",
            label="⚙️ System Info",
            description="View system configuration",
            icon="settings",
            payload={},
        ),
        cl.Action(
            name="clear_history",
            label="🗑️ Clear Chat",
            description="Clear conversation history",
            icon="trash",
            payload={},
        ),
    ]

    await cl.Message(
        content="### 🎛️ Quick Actions",
        actions=actions,
    ).send()


if __name__ == "__main__":
    cl.run()
