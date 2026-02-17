"""Custom UI components for Chainlit."""
import chainlit as cl
from typing import Any, List


class SourceDisplay:
    """Display source documents with formatting."""

    @staticmethod
    async def display_sources(sources: List[dict[str, Any]]) -> cl.Message:
        """
        Display source documents in a formatted way.

        Args:
            sources: List of source documents with metadata

        Returns:
            Chainlit message with sources
        """
        if not sources:
            return await cl.Message(content="No sources found.").send()

        content = "## 📚 Source Documents\n\n"

        for i, source in enumerate(sources, 1):
            metadata = source.get("metadata", {})
            filename = metadata.get("filename", f"Source {i}")
            page_numbers = metadata.get("page_numbers")

            content += f"### Source {i}: {filename}\n"

            if page_numbers:
                content += f"**Pages:** {', '.join(map(str, page_numbers))}\n"

            score = source.get("score")
            if score:
                content += f"**Relevance:** {score:.2%}\n"

            content += f"\n{source.get('content', '')[:300]}...\n\n"

            # Add separator
            content += "---\n\n"

        return await cl.Message(content=content).send()


class DocumentStats:
    """Display document statistics."""

    @staticmethod
    async def display_stats(documents: List[dict[str, Any]]) -> cl.Message:
        """
        Display document statistics.

        Args:
            documents: List of documents

        Returns:
            Chainlit message with stats
        """
        if not documents:
            return await cl.Message(content="No documents available.").send()

        total_docs = len(documents)
        total_chunks = sum(doc.get("chunk_count", 0) for doc in documents)
        total_size = sum(doc.get("file_size", 0) for doc in documents) / (1024 * 1024)

        content = f"""## 📊 Document Statistics

- **Total Documents:** {total_docs}
- **Total Chunks:** {total_chunks}
- **Total Size:** {total_size:.2f} MB
- **Average Chunks per Doc:** {total_chunks / total_docs:.1f}

### Documents by Type:
"""

        # Group by file type
        by_type = {}
        for doc in documents:
            file_type = doc.get("file_type", "unknown")
            by_type[file_type] = by_type.get(file_type, 0) + 1

        for file_type, count in sorted(by_type.items()):
            content += f"- **{file_type}:** {count}\n"

        return await cl.Message(content=content).send()


class WelcomeMessage:
    """Welcome message component."""

    @staticmethod
    async def display() -> cl.Message:
        """Display welcome message."""
        content = """# 👋 Welcome to RAG Assistant!

I'm your AI-powered document assistant. Here's what I can do:

## 🎯 Features
- **📄 Upload Documents:** PDF, DOCX, and TXT files supported
- **🔍 Semantic Search:** Find relevant information instantly
- **💬 Ask Questions:** Get AI-generated answers with citations
- **📚 Source Verification:** View original documents for accuracy

## 🚀 Getting Started
1. Click **Upload Document** to add your files
2. Ask me anything about your documents
3. I'll provide answers with source citations

## 💡 Tips
- Upload multiple documents for comprehensive answers
- Ask specific questions for better results
- Check sources to verify information

Ready? Upload a document or ask a question!
"""

        return await cl.Message(content=content).send()


class ThinkingIndicator:
    """Thinking indicator for async operations."""

    def __init__(self, name: str = "Thinking"):
        """Initialize thinking indicator."""
        self.name = name
        self.step = None

    async def __aenter__(self):
        """Enter context manager."""
        self.step = cl.Step(name=self.name, type="run")
        await self.step.send()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit context manager."""
        if self.step:
            self.step.output = "Done!"
            await self.step.update()

    async def update(self, message: str):
        """Update thinking message."""
        if self.step:
            self.step.output = message
            await self.step.update()


class ErrorDisplay:
    """Error display component."""

    @staticmethod
    async def display_error(error: Exception, context: str = "") -> cl.Message:
        """
        Display error message.

        Args:
            error: Exception to display
            context: Additional context about the error

        Returns:
            Chainlit message with error
        """
        content = f"### ❌ Error"

        if context:
            content += f"\n\n**Context:** {context}"

        content += f"\n\n**Message:** {str(error)}"

        return await cl.Message(content=content).send()


class ProgressBar:
    """Progress bar for long-running operations."""

    def __init__(self, total: int, title: str = "Processing"):
        """Initialize progress bar."""
        self.total = total
        self.current = 0
        self.title = title
        self.step = None

    async def start(self):
        """Start progress tracking."""
        self.step = cl.Step(
            name=self.title,
            type="run",
            output=f"0 / {self.total} completed",
        )
        await self.step.send()

    async def update(self, increment: int = 1, message: str = ""):
        """Update progress."""
        self.current += increment
        progress = (self.current / self.total) * 100

        output = f"{self.current} / {self.total} completed ({progress:.1f}%)"
        if message:
            output += f"\n{message}"

        if self.step:
            self.step.output = output
            await self.step.update()

    async def finish(self, message: str = "Complete!"):
        """Finish progress tracking."""
        if self.step:
            self.step.output = f"✅ {message}"
            await self.step.update()
