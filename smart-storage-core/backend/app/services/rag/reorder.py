from typing import List
from langchain.schema import Document

class ContextReorder:
    @staticmethod
    def reorder_documents(docs: List[Document]) -> List[Document]:
        """
        Reorders documents so that the most relevant (highest score) 
        are at the beginning and end of the list.
        Input:  [1, 2, 3, 4, 5] (Sorted by relevance descending)
        Output: [1, 3, 5, 4, 2]
        """
        if len(docs) < 3:
            return docs

        # Assuming docs are already sorted by relevance (descending)
        # We want a curve like: High --- Low --- High
        
        reordered = []
        # Create a deque-like structure using list slicing
        # 1. Pop Best -> Start
        # 2. Pop Next Best -> End
        # 3. Pop Next Best -> Start ...
        
        # Simpler algorithm:
        # Alternating insertion
        reordered = [None] * len(docs)
        
        # Pointers
        left = 0
        right = len(docs) - 1
        
        for i, doc in enumerate(docs):
            if i % 2 == 0:
                reordered[left] = doc
                left += 1
            else:
                reordered[right] = doc
                right -= 1
                
        return reordered

context_reorder = ContextReorder()