"""Validate structure, evidence and measured geometry, not semantic model accuracy."""
from affine import Affine
from backend.app.schemas.models import RawPrediction,ValidatedPrediction,InferenceProvenance
from backend.app.pipeline.files import PipelineError


def validate_prediction(raw, request, card, approval, prepared, provenance, *, verified_masks=None):
    try:prediction=RawPrediction.model_validate(raw)
    except ValueError as exc:raise PipelineError('MODEL_OUTPUT_INVALID','Malformed prediction contract.') from exc
    if prediction.task!=request.task or request.task not in card.tasks:raise PipelineError('UNSUPPORTED_TASK','Prediction task is not the requested registered capability.')
    inputs={p['image_id']:p for p in prepared}
    if set(prediction.evidence_image_ids)!=set(inputs) or len(prediction.evidence_image_ids)!=len(inputs):
        raise PipelineError('MISSING_EVIDENCE','Every consumed input requires a valid evidence reference, including both paired images.')
    answer_task=request.task not in ('caption','grounding','change_detection')
    if answer_task:
        if not prediction.answer or prediction.visual_description or prediction.boxes or prediction.change or prediction.external_context:
            raise PipelineError('MODEL_OUTPUT_INVALID','Question-answering requires only its answer/evidence fields.')
        if request.answer_kind=='binary' and prediction.answer not in ('yes','no'):raise PipelineError('INVALID_ANSWER','Binary answer must be yes or no.')
        if request.answer_kind=='mcq':
            index=prediction.selected_option
            if index is None or index>=len(request.options) or prediction.answer!=request.options[index]:raise PipelineError('INVALID_ANSWER','MCQ answer must match its declared selected option.')
        elif prediction.selected_option is not None:raise PipelineError('INVALID_ANSWER','Option index is only valid for MCQ.')
    elif prediction.answer is not None or prediction.selected_option is not None:
        raise PipelineError('MODEL_OUTPUT_INVALID','Non-QA output cannot include a QA answer.')
    spatial=[]
    if request.task=='caption':
        if not prediction.visual_description or prediction.boxes or prediction.change:raise PipelineError('MODEL_OUTPUT_INVALID','Caption output requires a visual description.')
        for claim in prediction.external_context:
            observed=inputs.get(claim.image_id,{})
            if observed.get(claim.field+'_source')!=claim.source or observed.get(claim.field)!=claim.value:
                raise PipelineError('UNVERIFIED_CONTEXT','Caption context is not supported by the supplied metadata evidence.')
    elif prediction.visual_description or prediction.external_context:raise PipelineError('MODEL_OUTPUT_INVALID','Caption fields on a non-caption task.')
    if request.task=='grounding':
        if not prediction.boxes or prediction.change:raise PipelineError('MODEL_OUTPUT_INVALID','Grounding needs bounded spatial evidence.')
        for box in prediction.boxes:
            image=inputs.get(box.image_id)
            if image is None or box.xyxy[2]>image['width'] or box.xyxy[3]>image['height']:
                raise PipelineError('INVALID_GEOMETRY','Box lies outside its original input image.')
            x0,y0,x1,y1=box.xyxy
            polygon=[Affine(*image['transform'])@p for p in ((x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0))] if image['crs'] else None
            spatial.append({'image_id':box.image_id,'original_width':image['width'],'original_height':image['height'],
                            'box':box.model_dump(mode='json'),'crs':image['crs'],'polygon':polygon})
    elif prediction.boxes:raise PipelineError('MODEL_OUTPUT_INVALID','Boxes on a non-grounding output.')
    if request.task=='change_detection':
        change=prediction.change
        if change is None or [change.before_id,change.after_id]!=[p['image_id'] for p in prepared]:raise PipelineError('INVALID_CHANGE','Before/after references must match input order.')
        if not set(change.classes)<=set(card.change_classes):raise PipelineError('INVALID_CHANGE','Unsupported change class.')
        mask=(verified_masks or {}).get(change.mask_artifact_id)
        if mask is None:raise PipelineError('UNVERIFIED_CHANGE_MASK','No independently verified aligned mask artifact is available.')
        first=prepared[0]
        if any(mask[k]!=first[k] for k in ('width','height','crs','transform')) or not set(mask['observed_classes'])<=set(change.classes):
            raise PipelineError('INVALID_CHANGE','Verified mask geometry/classes disagree with the input grid.')
        spatial.append({'mask_artifact_id':change.mask_artifact_id,'sha256':mask['sha256'],
                        'before_id':change.before_id,'after_id':change.after_id,'crs':first['crs']})
    elif prediction.change:raise PipelineError('INVALID_CHANGE','Change mask on an unsupported output task.')
    confidence=prediction.confidence
    method=card.confidence_method
    if confidence.kind!='unavailable':
        if method is None or confidence.kind!=method.kind or confidence.method_id!=method.method_id:
            raise PipelineError('INVALID_CONFIDENCE','Score is not backed by the declared validated confidence method.')
        if confidence.kind=='calibrated' and not approval.calibration_verified:
            raise PipelineError('INVALID_CONFIDENCE','Calibration has not been reviewed by the application.')
    provenance=InferenceProvenance.model_validate(provenance)
    if provenance.model_id!=card.model_id or provenance.model_version!=card.version or provenance.model_digest!=request.expected_model_digest or provenance.preprocessing_version!=request.preprocessing_version:
        raise PipelineError('OUTPUT_PROVENANCE','Model/preprocessing identity differs from the pinned request.')
    if provenance.model_artifact_hashes!={f.path:f.sha256 for f in card.files} or provenance.adapter_id!=card.adapter_id:
        raise PipelineError('OUTPUT_PROVENANCE','Artifact/adapter provenance differs from the registered model.')
    if provenance.input_hashes!={p['image_id']:p['sha256'] for p in prepared} or provenance.preprocessing!=prepared or provenance.completed_at<provenance.started_at:
        raise PipelineError('OUTPUT_PROVENANCE','Input/processing provenance is inconsistent.')
    return ValidatedPrediction(question=request.question,prediction=prediction,spatial_evidence=spatial,provenance=provenance,
        limitations=['Output structure/evidence references validated; semantic correctness is not certified.',
                     'Grid compatibility does not certify image-content registration or radiometric calibration.']+
                    [warning for recipe in prepared for warning in recipe.get('warnings',[])]+
                    (['RGB-trained research model: generated counts, ratios and land-cover claims are not measured geospatial evidence.',
                      'The original training base revision was not recorded; local CPU generation may differ from Kaggle FP16.']
                     if card.adapter_id=='smolvlm_lora_cpu_v1' else []))
