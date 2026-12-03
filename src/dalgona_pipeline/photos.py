"""Photo preparation. Color segmentation is a baseline, not universal segmentation."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps
from .convert import png_path  # noqa: F401  (re-export)


def read_rgb(path):
    path = Path(path)
    if path.suffix.lower() != '.png':
        raise ValueError(f'Expected PNG (convert first with convert_to_png): {path}')
    return np.asarray(Image.open(path).convert('RGB')).copy()


def prepare_photo(path, settings, mask_path=None):
    from scipy.ndimage import distance_transform_edt
    rgb = read_rgb(path)
    if mask_path:
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask is None or mask.shape != rgb.shape[:2]:
            raise ValueError('Mask must match the EXIF-oriented photo dimensions')
        mask = (mask > 127).astype(np.uint8) * 255
    else:
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        mask = cv2.inRange(hsv, np.array(settings['hsv_lower']), np.array(settings['hsv_upper']))
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise ValueError(f'No object mask in {path}; provide a corrected mask')
    outer = [i for i in range(len(contours)) if hierarchy[0, i, 3] == -1]
    best = max(outer, key=lambda i: cv2.contourArea(contours[i]))
    contour = contours[best]
    area = cv2.contourArea(contour)
    if area < rgb.shape[0]*rgb.shape[1]*.005:
        raise ValueError('Detected object is too small; inspect mask or supply explicit mask')
    if any(cv2.contourArea(contours[i]) > .1*area for i in outer if i != best):
        raise ValueError('Multiple substantial objects/background regions detected; supply an isolated mask')
    if any(hierarchy[0, i, 3] == best and cv2.contourArea(c) > .015*area
           for i, c in enumerate(contours)):
        raise ValueError('Large interior holes detected: solid-disk model is not suitable for this mask')
    x,y,w,h = cv2.boundingRect(contour)
    if x<=0 or y<=0 or x+w>=rgb.shape[1] or y+h>=rgb.shape[0]:
        raise ValueError('Object mask touches image boundary; need an uncropped object')
    mask[:] = 0
    cv2.drawContours(mask, [contour], -1, 255, -1)
    pad = int(settings.get('padding_px', 40))
    x0,y0=max(0,x-pad),max(0,y-pad)
    x1,y1=min(rgb.shape[1],x+w+pad),min(rgb.shape[0],y+h+pad)
    crop=rgb[y0:y1,x0:x1]; cm=mask[y0:y1,x0:x1]
    nearest=distance_transform_edt(cm==0, return_distances=False, return_indices=True)
    filled=crop[nearest[0],nearest[1]]
    texture=Image.fromarray(filled).resize((settings.get('texture_size',2048),)*2)
    # Normalized photo coordinates follow largest dimension, preserving outline aspect ratio.
    center=np.array([x+(w-1)/2,y+(h-1)/2]); scale=max(w-1,h-1)/2
    outline=(contour[:,0,:]-center)/scale; outline[:,1]*=-1
    inside_center=mask[int(round(center[1])),int(round(center[0]))]>0
    if not inside_center:
        raise ValueError('Object center outside mask: this radial solid-object model cannot represent the shape')
    return {'rgb':rgb,'mask':mask,'texture':texture,'outline':outline,
            'center_px':center,'scale_px':scale,'crop':[x0,y0,x1,y1],
            'bbox':[x,y,w,h],'method':'provided_mask' if mask_path else 'HSV_largest_component'}


def uv_coordinates(xy, photo, outer_radius, back=False, texture_scale=1., outline_radii=None):
    """Project model xy onto the photo. With outline_radii (photo outline radius per angle, in units of
    scale_px), each direction is stretched to the photo outline, so a circular model never samples
    background/shadow even when the photographed candy is not perfectly round."""
    p=xy.copy()/outer_radius
    if back:p[:,0]*=-1
    if outline_radii is not None:
        r=np.asarray(outline_radii);theta=np.arctan2(p[:,1],p[:,0])%(2*np.pi)
        p*=np.interp(theta,np.arange(len(r))*2*np.pi/len(r),r,period=2*np.pi)[:,None]
    q=p*photo['scale_px']*texture_scale
    q[:,1]*=-1
    q+=photo['center_px']; x0,y0,x1,y1=photo['crop']
    u=(q[:,0]-x0)/(x1-x0);v=(q[:,1]-y0)/(y1-y0)
    return np.c_[u/2+(.5 if back else 0),1-v]

def extract_trajectory(config_path):
    """Review-only dark-groove centerline extraction from a calibrated orthographic image."""
    import json, hashlib
    cfg_path=Path(config_path).resolve()
    cfg=json.loads(cfg_path.read_text())
    root=(cfg_path.parent/cfg.get('project_root','..')).resolve()
    out=root/cfg['output']
    cal=json.loads((out/'reference_calibration.json').read_text())
    image=cv2.imread(str(out/'reference.png'));gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    settings=cfg['extraction'];blur=cv2.GaussianBlur(gray,(0,0),settings['blur_sigma_px'])
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(settings['blackhat_size_px'],)*2)
    response=cv2.morphologyEx(blur,cv2.MORPH_BLACKHAT,kernel)
    yy,xx=np.indices(gray.shape);n=cal['size_px'];mpp=cal['meters_per_pixel']
    roi=(xx+.5-n/2)**2+(yy+.5-n/2)**2<(settings['roi_radius_mm']/1000/mpp)**2
    mask=((response>settings['threshold'])&roi).astype('uint8')*255
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
    if count<2:raise ValueError('No groove candidate')
    selected=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);mask=(labels==selected).astype('uint8')
    # Vectorized Zhang-Suen thinning; image intensities determine every path point.
    skeleton=mask.copy()
    for iteration in range(200):
        changed=False
        for phase in (0,1):
            a=np.pad(skeleton,1)
            p=[a[:-2,1:-1],a[:-2,2:],a[1:-1,2:],a[2:,2:],a[2:,1:-1],a[2:,:-2],a[1:-1,:-2],a[:-2,:-2]]
            neighbors=sum(p);transitions=sum(((p[i]==0)&(p[(i+1)%8]==1)).astype('uint8') for i in range(8))
            gate=(p[0]*p[2]*p[4]==0)&(p[2]*p[4]*p[6]==0) if phase==0 else (p[0]*p[2]*p[6]==0)&(p[0]*p[4]*p[6]==0)
            remove=(skeleton==1)&(neighbors>=2)&(neighbors<=6)&(transitions==1)&gate
            changed|=bool(remove.any());skeleton[remove]=0
        if not changed:break
    # Remove dangling branches rather than silently bridging large gaps.
    pruned=0
    for iteration in range(500):
        degree=cv2.filter2D(skeleton,-1,np.ones((3,3),np.uint8))-skeleton
        leaves=(skeleton==1)&(degree<=1)
        if not leaves.any():break
        pruned+=int(leaves.sum());skeleton[leaves]=0
    contours,hierarchy=cv2.findContours(skeleton*255,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    loops=[c for i,c in enumerate(contours) if hierarchy[0,i,3]>=0] if hierarchy is not None else []
    if not loops:raise ValueError('No closed loop after pruning; manual review required')
    # Trace the largest enclosed loop, excluding outward dangling branches.
    contour=max(loops,key=cv2.contourArea)[:,0,:].astype(float)
    if abs(cv2.contourArea(contour.astype('float32')))<10000:raise ValueError('No substantial closed umbrella loop')
    contour=sum(np.roll(contour,i,axis=0) for i in range(-4,5))/9
    contour=np.vstack([contour,contour[0]])
    cumulative=np.r_[0,np.cumsum(np.linalg.norm(np.diff(contour,axis=0),axis=1))]
    length=cumulative[-1]*mpp
    steps=int(np.ceil(length/(settings['sample_spacing_mm']/1000)))
    distances=np.linspace(0,cumulative[-1],steps+1)
    pixels=np.column_stack([np.interp(distances,cumulative,contour[:,axis]) for axis in (0,1)])
    local=np.column_stack([(pixels[:,0]+.5-n/2)*mpp,(n/2-pixels[:,1]-.5)*mpp])
    overlay=image.copy();cv2.polylines(overlay,[np.rint(pixels).astype('int32')],True,(0,255,0),2)
    cv2.circle(overlay,tuple(np.rint(pixels[0]).astype(int)),6,(0,0,255),-1)
    cv2.imwrite(str(out/'trajectory_overlay.jpg'),overlay);cv2.imwrite(str(out/'groove_mask.png'),mask*255);cv2.imwrite(str(out/'groove_centerline.png'),skeleton*255)
    payload={'status':'candidate_requires_review','source':'automatically extracted from reference.png; no manually traced anchors','image_sha256':hashlib.sha256((out/'reference.png').read_bytes()).hexdigest(),'frame':'candy_local','units':'meters','closed':True,'length_mm':length*1000,'sample_count':len(pixels),'pixel_points':pixels.tolist(),'xy_m':local.tolist(),'z_status':'not projected to 3D yet','pruned_branch_pixels':pruned,'limitations':['Dark image trough approximates groove center; no physical groove depth measurement.','Parameters tuned for umbrella/1; generalization to other photos not validated.','No IK, time parameterization, contact or collision checks.']}
    target=root/cfg['path_output'];target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(payload,indent=2)+'\n')
    (out/'extraction_report.json').write_text(json.dumps({k:v for k,v in payload.items() if k not in ['pixel_points','xy_m']},indent=2)+'\n')
    print(json.dumps({'path':str(target),'length_mm':payload['length_mm'],'samples':len(pixels),'pruned':pruned}))
