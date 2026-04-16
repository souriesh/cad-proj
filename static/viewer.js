/**
 * Three.js 3D STL Viewer
 *
 * Sets up a WebGL scene with studio lighting, grid, and OrbitControls
 * to display STL models loaded from the server.
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';

let scene, camera, renderer, controls, currentMesh, gridHelper;
let container, canvas;
let animationId;

/**
 * Initialize the 3D viewer.
 */
export function initViewer() {
    container = document.getElementById('viewer-container');
    canvas = document.getElementById('viewer-canvas');

    if (!container || !canvas) return;

    // Scene
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x08080e);

    // Camera
    const aspect = container.clientWidth / container.clientHeight;
    camera = new THREE.PerspectiveCamera(45, aspect, 0.1, 10000);
    camera.position.set(80, 60, 80);

    // Renderer
    renderer = new THREE.WebGLRenderer({
        canvas: canvas,
        antialias: true,
        alpha: false,
    });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.2;

    // Lighting — studio setup
    const ambient = new THREE.AmbientLight(0x404060, 0.6);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.2);
    keyLight.position.set(50, 80, 50);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.width = 1024;
    keyLight.shadow.mapSize.height = 1024;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0x7c3aed, 0.3);
    fillLight.position.set(-40, 30, -40);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(0x06b6d4, 0.4);
    rimLight.position.set(0, -20, -60);
    scene.add(rimLight);

    // Grid
    gridHelper = new THREE.GridHelper(200, 20, 0x1a1a2e, 0x111122);
    gridHelper.material.opacity = 0.4;
    gridHelper.material.transparent = true;
    scene.add(gridHelper);

    // Controls
    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.enablePan = true;
    controls.autoRotate = false;
    controls.minDistance = 5;
    controls.maxDistance = 2000;

    // Handle resize
    const resizeObserver = new ResizeObserver(() => handleResize());
    resizeObserver.observe(container);

    // Start render loop
    animate();
}

function animate() {
    animationId = requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
}

function handleResize() {
    if (!container || !renderer) return;
    const w = container.clientWidth;
    const h = container.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
}

/**
 * Load and display an STL file from a URL.
 * @param {string} url — URL to the STL file (e.g. /static/exports/model_abc.stl)
 */
export function loadSTL(url) {
    if (!scene) {
        console.warn('Viewer not initialized');
        return;
    }

    const placeholder = document.getElementById('viewer-placeholder');
    const unsupported = document.getElementById('viewer-unsupported');

    // Remove previous mesh
    if (currentMesh) {
        scene.remove(currentMesh);
        currentMesh.geometry.dispose();
        currentMesh.material.dispose();
        currentMesh = null;
    }

    // Check file extension
    const extension = url.split('.').pop().toLowerCase();
    if (extension === 'step' || extension === 'stp') {
        if (placeholder) placeholder.classList.add('hidden');
        if (unsupported) unsupported.classList.remove('hidden');
        return;
    }

    // Normal STL loading
    if (unsupported) unsupported.classList.add('hidden');

    const loader = new STLLoader();
    loader.load(
        url,
        (geometry) => {
            // Center geometry
            geometry.computeBoundingBox();
            geometry.center();

            // Material — metallic with accent tint
            const material = new THREE.MeshPhysicalMaterial({
                color: 0x8b8ba0,
                metalness: 0.4,
                roughness: 0.35,
                clearcoat: 0.3,
                clearcoatRoughness: 0.2,
                reflectivity: 0.6,
                envMapIntensity: 0.8,
            });

            currentMesh = new THREE.Mesh(geometry, material);
            currentMesh.castShadow = true;
            currentMesh.receiveShadow = true;
            scene.add(currentMesh);

            // Fit camera to model
            fitCameraToObject(currentMesh);

            // Hide placeholder
            if (placeholder) placeholder.classList.add('hidden');
        },
        undefined,
        (error) => {
            console.error('Error loading STL:', error);
            if (placeholder) placeholder.classList.remove('hidden');
        }
    );
}

/**
 * Fit the camera to show the full model.
 */
function fitCameraToObject(object) {
    const box = new THREE.Box3().setFromObject(object);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());

    const maxDim = Math.max(size.x, size.y, size.z);
    const fov = camera.fov * (Math.PI / 180);
    let cameraZ = maxDim / (2 * Math.tan(fov / 2));
    cameraZ *= 2.0;

    camera.position.set(
        center.x + cameraZ * 0.6,
        center.y + cameraZ * 0.5,
        center.z + cameraZ * 0.6
    );

    controls.target.copy(center);
    controls.update();

    camera.near = maxDim * 0.01;
    camera.far = maxDim * 100;
    camera.updateProjectionMatrix();

    // Adjust grid size
    const gridSize = Math.max(maxDim * 3, 200);
    scene.remove(gridHelper);
    gridHelper = new THREE.GridHelper(gridSize, 20, 0x1a1a2e, 0x111122);
    gridHelper.material.opacity = 0.4;
    gridHelper.material.transparent = true;
    scene.add(gridHelper);
}

/**
 * Clear the viewer.
 */
export function clearViewer() {
    if (currentMesh) {
        scene.remove(currentMesh);
        currentMesh.geometry.dispose();
        currentMesh.material.dispose();
        currentMesh = null;
    }
    const placeholder = document.getElementById('viewer-placeholder');
    const unsupported = document.getElementById('viewer-unsupported');
    
    if (unsupported) unsupported.classList.add('hidden');
    if (placeholder) placeholder.classList.remove('hidden');
}
