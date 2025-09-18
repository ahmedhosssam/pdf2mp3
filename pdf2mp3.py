#!/usr/bin/env python3

import asyncio
import argparse
import os
import sys

import pdfplumber
from edge_tts import Communicate
from pydub import AudioSegment

def chunk_text(text: str, max_chars: int = 4500) -> list[str]:
    """
    Split text into chunks under max_chars without breaking paragraphs.
    """
    paragraphs = text.splitlines()
    chunks, current = [], ""
    for para in paragraphs:
        if len(current) + len(para) + 1 <= max_chars:
            current += para + "\n"
        else:
            chunks.append(current)
            current = para + "\n"
    if current:
        chunks.append(current)
    return chunks

async def pdf_to_mp3(pdf_path: str, output_path: str, voice: str):
    # Extract text
    texts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                texts.append(page_text)
    if not texts:
        raise ValueError(f"No text found in PDF: {pdf_path}")
    full_text = "\n\n".join(texts)

    # Chunk and synthesize
    chunks = chunk_text(full_text)
    temp_files = []
    for idx, chunk in enumerate(chunks, 1):
        temp = f"_chunk_{idx}.mp3"
        print(f"Synthesizing chunk {idx}/{len(chunks)}...")
        await Communicate(chunk, voice).save(temp)
        temp_files.append(temp)

    # Combine
    print("Combining audio chunks...")
    combined = AudioSegment.empty()
    for tf in temp_files:
        combined += AudioSegment.from_file(tf, format="mp3")
    combined.export(output_path, format="mp3")
    print(f"Saved combined audio to: {output_path}")

    # Cleanup
    for tf in temp_files:
        os.remove(tf)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert PDF to MP3 using high-quality Edge TTS voices.")
    parser.add_argument("pdf", help="Input PDF file")
    parser.add_argument("mp3", help="Output MP3 file")
    parser.add_argument(
        "--voice", default="en-US-GuyNeural",
        help="TTS voice name (e.g., en-US-GuyNeural)"
    )
    args = parser.parse_args()
    try:
        asyncio.run(pdf_to_mp3(args.pdf, args.mp3, args.voice))
    except Exception as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)
