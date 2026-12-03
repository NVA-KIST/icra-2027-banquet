"""Config-driven two-photo solid dalgona modeling (front/back photos + measured dimensions)."""
import argparse
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import trimesh
import yaml
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist
from .photos import prepare_photo, uv_coordinates
from .convert import png_path
from .geometry import profile_parameters, radial_outline, fit_closed


def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def apply_photos(mesh,photos,dim,settings,fit_outline=False):
    # Per-face vertices avoid interpolating UVs across atlas islands at the equator.
    vertices=mesh.vertices[mesh.faces].reshape(-1,3)
    side=(mesh.triangles_center[:,2]<0).repeat(3)
    uv=np.empty((len(vertices),2))
    for back,name in [(False,'front'),(True,'back')]:
        sel=side==back
        angle=np.radians(settings.get(name+'_rotation_deg',0.))
        rotation=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
        outline_radii=radial_outline(photos[name]['outline'],smooth_sigma=2.) if fit_outline else None
        uv[sel]=uv_coordinates(vertices[sel,:2]@rotation.T,photos[name],profile_parameters(dim)[0],
                               back=back,texture_scale=settings.get(name+'_texture_scale',1.),outline_radii=outline_radii)
    atlas=Image.fromarray(np.hstack([np.array(photos['front']['texture']),np.array(photos['back']['texture'])]))
    result=trimesh.Trimesh(vertices,np.arange(len(vertices)).reshape(-1,3),process=False)
    result.vertex_normals=mesh.vertex_normals[mesh.faces].reshape(-1,3)
    result.visual=trimesh.visual.TextureVisuals(uv=uv,material=trimesh.visual.material.PBRMaterial(
        name='front_back_photos',baseColorTexture=atlas,roughnessFactor=.85,metallicFactor=0))
    return result,atlas


def run(config_path,output_override=None):
    config_path=Path(config_path).resolve()
    cfg=yaml.safe_load(config_path.read_text());root=(config_path.parent/cfg.get('project_root','..')).resolve()
    def resolve(p):return (root/p).resolve()
    def rel(p):return Path(p).resolve().relative_to(root).as_posix()  # project-relative for records
    dim=cfg['dimensions'];profile_parameters(dim)
    out=Path(output_override).resolve() if output_override else resolve(cfg['output'])
    if out.exists() and any(out.iterdir()):raise ValueError(f'Output already contains files: {out}. Choose a new output directory.')
    settings=cfg['photos'];photos={};sources={}
    # Validate photos before creating an output directory.
    for name in ['front','back']:
        original=resolve(settings[name]);path=png_path(original,name)
        if not path.exists():raise ValueError(f'Missing PNG {rel(path)}; build_dalgona.py converts {rel(original)} first')
        mask=resolve(settings[name+'_mask']) if settings.get(name+'_mask') else None
        photos[name]=prepare_photo(path,settings,mask)
        sources[name]={'original':rel(original),'path':rel(path),'sha256':sha(path),'mask_path':rel(mask) if mask else None,
                       'mask_sha256':sha(mask) if mask else None,'segmentation':photos[name]['method']}
    radii=radial_outline(photos['front']['outline'],smooth_sigma=cfg.get('outline_smoothing',2.))
    # Explicit support boundary: one approximately round, star-convex solid candy.
    outline=photos['front']['outline'];norm_area=abs(cv2.contourArea(outline.astype('float32')))
    angles=np.arange(len(radii))*2*np.pi/len(radii)
    reconstructed=np.c_[radii*np.cos(angles),radii*np.sin(angles)]
    fill_ratio=norm_area/max(abs(cv2.contourArea(reconstructed.astype('float32'))),1e-9)
    if fill_ratio<.92 or radii.min()/radii.max()<.65:
        raise ValueError('Non-radial/deeply concave outline: needs a different geometry model, not this disk pipeline')
    outline_mode=cfg.get('outline','photo')
    if outline_mode not in ('photo','circle'):raise ValueError('outline must be photo or circle')
    if outline_mode=='circle':radii=np.ones(len(radii))  # axisymmetric, like the measured umbrella_1 asset
    fitted,fit_info=fit_closed(dim,radii,angular_samples=cfg.get('angular_samples',256),radial_samples=cfg.get('radial_samples',64))
    textured,atlas=apply_photos(fitted,photos,dim,settings,fit_outline=outline_mode=='circle')
    out.mkdir(parents=True,exist_ok=True)
    for name,photo in photos.items():
        cv2.imwrite(str(out/(name+'_mask.png')),photo['mask'])
        rgb=photo['rgb'].copy();rgb[photo['mask']==0]=(rgb[photo['mask']==0]*.15).astype('uint8')
        preview=Image.fromarray(rgb);preview.thumbnail((1000,1000));preview.save(out/(name+'_mask_preview.jpg'))
    fitted.export(out/'fitted_geometry.ply');textured.export(out/'model.glb');textured.export(out/'model.obj');atlas.save(out/'photo_atlas.png')
    n=fit_info['top_vertex_count'];thickness=(fitted.vertices[:n,2]-fitted.vertices[n:2*n,2])*1000
    report={'sources':sources,'dimensions_requested_mm':dim,'fit':fit_info,
            'outline':outline_mode,'outline_smoothing_bins':cfg.get('outline_smoothing',2.),'actual_extents_mm':(fitted.extents*1000).tolist(),
            'actual_thickness_range_mm':[float(thickness.min()),float(thickness.max())],
            'actual_max_diameter_mm':float(pdist(fitted.vertices[ConvexHull(fitted.vertices[:,:2]).vertices,:2]).max()*1000),
            'watertight':bool(fitted.is_watertight),'winding_consistent':bool(fitted.is_winding_consistent),
            'face_count':len(fitted.faces),'limitations':[
                'Two opposite photos do not determine thickness, hidden side shape, or groove depth.',
                'Dimensions and radial rim profile are explicit user measurements/priors, not inferred from photos.',
                'Photo segmentation and orientation must be inspected; color masking is not universal.',
                'Supported input: one approximately round, solid, star-convex object without large holes.',
                'Front/back photos must share physical upright orientation; mirrored back projection assumes this.',
                'No groove depth is modeled; the umbrella pattern is photo texture only.',
                'Side texture is projected from front/back photos, not independently observed.']}
    (out/'report.json').write_text(json.dumps(report,indent=2));(out/'config_used.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True))
    print(json.dumps({'output':rel(out) if out.is_relative_to(root) else str(out),'watertight':report['watertight'],
                      'extents_mm':report['actual_extents_mm'],'thickness_mm':report['actual_thickness_range_mm']},indent=2))
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--config',required=True);ap.add_argument('--output');a=ap.parse_args()
    run(a.config,a.output)
