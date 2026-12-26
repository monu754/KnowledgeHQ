from .config import settings
from .models import UsageEvent
from .pricing import estimate_cost


def record_provider(db,user,kind,result,model,success=True,request_id=None):
    inputs = result.input_tokens if result else 0
    outputs = result.output_tokens if result else 0
    model = result.model if result else model
    db.add(UsageEvent(organization_id=user.organization_id,user_id=user.id,kind=kind,model=model,request_id=request_id,api_requests=1,input_tokens=inputs,output_tokens=outputs,estimated_cost=estimate_cost(model,inputs,outputs,settings().model_pricing_json) if result else None,success=success))
