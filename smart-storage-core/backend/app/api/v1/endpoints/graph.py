from fastapi import APIRouter, Depends
from app.services.graph.connector import GraphService
from app.core.security import get_current_user_id

router = APIRouter()

@router.get("/visualize")
def get_graph_data(user_id: str = Depends(get_current_user_id)):
    gs = GraphService.get_instance()
    # In a real app, filter by User's projects
    data = gs.get_visualization_data()
    return data