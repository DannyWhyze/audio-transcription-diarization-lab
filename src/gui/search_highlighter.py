"""
Qt search highlighter: highlights all query matches amber and the active one
indigo, mirroring the Tk text-tag behaviour of Plan 013.
"""

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat

MATCH_ALL_COLOR = "#b45309"  # amber
MATCH_ACTIVE_COLOR = "#4f46e5"  # indigo


class SearchHighlighter(QSyntaxHighlighter):
    """Re-highlights document ranges on demand; keeps the editor text editable."""

    def __init__(self, document):
        super().__init__(document)
        self._ranges: list[tuple[int, int]] = []
        self._active = -1
        self._fmt_all = QTextCharFormat()
        self._fmt_all.setBackground(QColor(MATCH_ALL_COLOR))
        self._fmt_all.setForeground(QColor("#ffffff"))
        self._fmt_active = QTextCharFormat()
        self._fmt_active.setBackground(QColor(MATCH_ACTIVE_COLOR))
        self._fmt_active.setForeground(QColor("#ffffff"))

    def set_matches(self, ranges, active=-1):
        """Stores the match ranges and repaints the document."""
        self._ranges = ranges
        self._active = active
        self.rehighlight()

    def highlightBlock(self, text):
        block_pos = self.currentBlock().position()
        block_end = block_pos + len(text)
        for index, (start, end) in enumerate(self._ranges):
            if end <= block_pos or start >= block_end:
                continue
            rel_start = max(start - block_pos, 0)
            rel_end = min(end - block_pos, len(text))
            if rel_start >= rel_end:
                continue
            fmt = self._fmt_active if index == self._active else self._fmt_all
            self.setFormat(rel_start, rel_end - rel_start, fmt)
