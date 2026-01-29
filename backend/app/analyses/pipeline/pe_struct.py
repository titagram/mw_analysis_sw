"""PE (Portable Executable) structure analysis module.

Parses PE files to extract:
- Machine type
- Timestamp
- Entry point
- Sections with entropy
- Import table summary
- Overlay detection
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

try:
    import pefile
    PEFILE_AVAILABLE = True
except ImportError:
    PEFILE_AVAILABLE = False

from app.analyses.pipeline.entropy import calculate_shannon_entropy


@dataclass
class PESectionInfo:
    """PE section information."""
    name: str
    size: int
    entropy_avg: float
    entropy_max: float
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "size": self.size,
            "entropy_avg": round(self.entropy_avg, 4),
            "entropy_max": round(self.entropy_max, 4),
        }


@dataclass
class PEImportsInfo:
    """PE imports summary."""
    dll_count: int
    function_count: int
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "dll_count": self.dll_count,
            "function_count": self.function_count,
        }


@dataclass
class PEOverlayInfo:
    """PE overlay information."""
    present: bool
    size_bytes: int
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "present": self.present,
            "size_bytes": self.size_bytes,
        }


@dataclass
class PEStructResult:
    """Complete PE structure analysis result."""
    is_pe: bool
    machine: str | None
    timestamp: int | None
    entrypoint_rva: int | None
    sections: list[PESectionInfo]
    imports: PEImportsInfo | None
    overlay: PEOverlayInfo | None
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result: dict[str, Any] = {
            "is_pe": self.is_pe,
        }
        
        if self.is_pe:
            result.update({
                "machine": self.machine,
                "timestamp": self.timestamp,
                "entrypoint_rva": self.entrypoint_rva,
                "sections": [s.to_dict() for s in self.sections],
                "imports": self.imports.to_dict() if self.imports else None,
                "overlay": self.overlay.to_dict() if self.overlay else None,
            })
        
        return result


def compute_section_entropy(section_data: bytes, block_size: int = 256) -> tuple[float, float]:
    """Compute average and max entropy for a section."""
    if len(section_data) == 0:
        return 0.0, 0.0
    
    entropies = []
    offset = 0
    while offset < len(section_data):
        block = section_data[offset:offset + block_size]
        if len(block) >= block_size // 2:
            entropies.append(calculate_shannon_entropy(block))
        offset += block_size
    
    if not entropies:
        return 0.0, 0.0
    
    return sum(entropies) / len(entropies), max(entropies)


def compute_pe_struct(data: bytes) -> PEStructResult:
    """
    Analyze PE structure of binary data.
    
    Args:
        data: Binary data to analyze
    
    Returns:
        PEStructResult with PE information (or is_pe=False if not a PE file)
    """
    # Check for MZ header
    if len(data) < 2 or data[:2] != b'MZ':
        return PEStructResult(
            is_pe=False,
            machine=None,
            timestamp=None,
            entrypoint_rva=None,
            sections=[],
            imports=None,
            overlay=None,
        )
    
    if not PEFILE_AVAILABLE:
        # pefile not available, return basic result
        return PEStructResult(
            is_pe=True,
            machine=None,
            timestamp=None,
            entrypoint_rva=None,
            sections=[],
            imports=None,
            overlay=None,
        )
    
    try:
        pe = pefile.PE(data=data)
    except pefile.PEFormatError:
        return PEStructResult(
            is_pe=False,
            machine=None,
            timestamp=None,
            entrypoint_rva=None,
            sections=[],
            imports=None,
            overlay=None,
        )
    
    # Extract machine type
    machine = hex(pe.FILE_HEADER.Machine)
    
    # Extract timestamp
    timestamp = pe.FILE_HEADER.TimeDateStamp
    
    # Extract entry point
    entrypoint_rva = pe.OPTIONAL_HEADER.AddressOfEntryPoint
    
    # Process sections
    sections = []
    for section in pe.sections:
        section_name = section.Name.rstrip(b'\x00').decode('utf-8', errors='replace')
        section_data = section.get_data()
        avg_entropy, max_entropy = compute_section_entropy(section_data)
        
        sections.append(PESectionInfo(
            name=section_name,
            size=len(section_data),
            entropy_avg=avg_entropy,
            entropy_max=max_entropy,
        ))
    
    # Process imports
    imports = None
    if hasattr(pe, 'DIRECTORY_ENTRY_IMPORT'):
        dll_count = len(pe.DIRECTORY_ENTRY_IMPORT)
        function_count = sum(
            len(entry.imports) for entry in pe.DIRECTORY_ENTRY_IMPORT
        )
        imports = PEImportsInfo(dll_count=dll_count, function_count=function_count)
    
    # Detect overlay
    overlay = None
    overlay_offset = pe.get_overlay_data_start_offset()
    if overlay_offset is not None:
        overlay_size = len(data) - overlay_offset
        overlay = PEOverlayInfo(present=True, size_bytes=overlay_size)
    else:
        overlay = PEOverlayInfo(present=False, size_bytes=0)
    
    pe.close()
    
    return PEStructResult(
        is_pe=True,
        machine=machine,
        timestamp=timestamp,
        entrypoint_rva=entrypoint_rva,
        sections=sections,
        imports=imports,
        overlay=overlay,
    )
