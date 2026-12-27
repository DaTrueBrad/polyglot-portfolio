use wasm_bindgen::prelude::*;

/// Number of contiguous `f32` values per particle: `[x, y, vx, vy]` (16 bytes / particle).
const STRIDE: usize = 4;

/// Uniform spatial hash grid cell dimension in logical pixels.
const CELL_SIZE: f32 = 26.0;

/// Bounded neighbor evaluations per cell and per particle so even extreme
/// mouse-attractor singularities stay strictly O(N) at 60+ FPS.
const MAX_PER_CELL: usize = 10;
const MAX_NEIGHBORS: usize = 42;

/// Symplectic Euler substeps per animation frame for orbital & flocking stability.
const SUBSTEPS: usize = 2;

/// Maximum particle count guardrail (< u16::MAX so u16 cell_counts can never overflow).
const MAX_PARTICLES: usize = 60_000;

#[derive(Clone, Copy)]
struct PresetParams {
    perception_r: f32,
    sep_r: f32,
    sep_w: f32,
    ali_w: f32,
    coh_w: f32,
    min_speed: f32,
    max_speed: f32,
    drag: f32,
    halo_v0_sq: f32,
    halo_core_sq: f32,
    central_swirl: f32,
    jet_shear: f32,
    thermal_wave: f32,
    wrap_x: bool,
}

impl PresetParams {
    #[inline]
    fn from_id(id: u8) -> Self {
        match id {
            // 1: Galactic Accretion Vortex (isothermal dark-matter halo rotation curve)
            1 => Self {
                perception_r: 24.0,
                sep_r: 10.5,
                sep_w: 120.0,
                ali_w: 1.25,
                coh_w: 0.65,
                min_speed: 36.0,
                max_speed: 255.0,
                drag: 0.9985,
                halo_v0_sq: 150.0 * 150.0,
                halo_core_sq: 56.0 * 56.0,
                central_swirl: 32.0,
                jet_shear: 0.0,
                thermal_wave: 0.0,
                wrap_x: false,
            },
            // 2: Plasma Repulsion Lattice (viscous electrostatic crystal fluid)
            2 => Self {
                perception_r: 26.0,
                sep_r: 20.0,
                sep_w: 260.0,
                ali_w: 1.9,
                coh_w: 0.75,
                min_speed: 10.0,
                max_speed: 195.0,
                drag: 0.968,
                halo_v0_sq: 42.0 * 42.0,
                halo_core_sq: 90.0 * 90.0,
                central_swirl: 10.0,
                jet_shear: 0.0,
                thermal_wave: 28.0,
                wrap_x: false,
            },
            // 3: Kelvin-Helmholtz Collider (counter-streaming shear jets + vortex roll-up)
            3 => Self {
                perception_r: 25.0,
                sep_r: 11.5,
                sep_w: 165.0,
                ali_w: 2.9,
                coh_w: 1.35,
                min_speed: 52.0,
                max_speed: 235.0,
                drag: 0.994,
                halo_v0_sq: 0.0,
                halo_core_sq: 1.0,
                central_swirl: 0.0,
                jet_shear: 175.0,
                thermal_wave: 0.0,
                wrap_x: true,
            },
            // 0 (Default): Boids Murmuration (Craig Reynolds 3-rule emergent flocking)
            _ => Self {
                perception_r: 26.0,
                sep_r: 12.5,
                sep_w: 155.0,
                ali_w: 3.5,
                coh_w: 2.4,
                min_speed: 58.0,
                max_speed: 195.0,
                drag: 0.996,
                halo_v0_sq: 0.0,
                halo_core_sq: 1.0,
                central_swirl: 0.0,
                jet_shear: 0.0,
                thermal_wave: 0.0,
                wrap_x: false,
            },
        }
    }
}

/// Fast deterministic SplitMix32 / XorShift32 PRNG (zero external crate dependencies).
struct Rng32 {
    state: u32,
}

impl Rng32 {
    #[inline]
    fn new(seed: u32) -> Self {
        Self {
            state: if seed == 0 { 0x9E37_79B9 } else { seed },
        }
    }

    #[inline]
    fn next_u32(&mut self) -> u32 {
        let mut x = self.state;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        self.state = x;
        x.wrapping_mul(0x85EB_CA6B)
    }

    #[inline]
    fn next_f32(&mut self) -> f32 {
        (self.next_u32() >> 8) as f32 * (1.0 / 16_777_216.0)
    }

    #[inline]
    fn range(&mut self, min: f32, max: f32) -> f32 {
        min + (max - min) * self.next_f32()
    }
}

/// Exposes WebAssembly linear memory handle so JavaScript can construct
/// zero-copy `Float32Array` and `Uint16Array` views directly over Rust buffers.
#[wasm_bindgen]
pub fn wasm_memory() -> JsValue {
    wasm_bindgen::memory()
}

/// Real-time 2D spatial-hashed Boids & Gravity particle simulation stored in
/// flat contiguous linear memory (`[x0, y0, vx0, vy0, x1, y1, vx1, vy1, ...]`).
///
/// Uses counting-sort spatial binning (`sorted_state`) so every 3x3 cell neighborhood
/// query streams sequentially through contiguous L1 cache lines with zero allocations.
#[wasm_bindgen]
pub struct Simulation {
    count: usize,
    width: f32,
    height: f32,
    preset: u8,
    seed: u32,
    sim_time: f32,

    // Double-buffered flat particle state: length = count * 4
    state: Vec<f32>,
    sorted_state: Vec<f32>,

    // Zero-allocation counting-sort spatial hash buffers
    grid_cols: usize,
    grid_rows: usize,
    cell_counts: Vec<u16>,
    cell_offsets: Vec<u32>,
    cell_cursors: Vec<u32>,
    particle_cells: Vec<u32>,

    // Interactive pointer force field (mode: 0 = off, 1 = attract, -1 = repel)
    pointer_x: f32,
    pointer_y: f32,
    pointer_mode: i8,
    pointer_radius: f32,
    pointer_strength: f32,
}

#[inline]
fn sanitize_world_dim(value: f32) -> f32 {
    if !value.is_finite() {
        120.0
    } else {
        value.clamp(120.0, 16384.0)
    }
}

#[wasm_bindgen]
impl Simulation {
    #[wasm_bindgen(constructor)]
    pub fn new(count: usize, width: f32, height: f32, preset: u8, seed: u32) -> Simulation {
        let clamped_count = count.clamp(1, MAX_PARTICLES);
        let w = sanitize_world_dim(width);
        let h = sanitize_world_dim(height);
        let cols = ((w / CELL_SIZE).ceil() as usize).max(1);
        let rows = ((h / CELL_SIZE).ceil() as usize).max(1);
        let num_cells = cols * rows;

        let mut sim = Simulation {
            count: clamped_count,
            width: w,
            height: h,
            preset: preset.min(3),
            seed,
            sim_time: 0.0,
            state: vec![0.0; clamped_count * STRIDE],
            sorted_state: vec![0.0; clamped_count * STRIDE],
            grid_cols: cols,
            grid_rows: rows,
            cell_counts: vec![0; num_cells],
            cell_offsets: vec![0; num_cells + 1],
            cell_cursors: vec![0; num_cells],
            particle_cells: vec![0; clamped_count],
            pointer_x: w * 0.5,
            pointer_y: h * 0.5,
            pointer_mode: 0,
            pointer_radius: 220.0,
            pointer_strength: 1.0,
        };

        sim.seed_particles(seed);
        sim.rebuild_spatial_grid();
        sim
    }

    /// Pointer to contiguous `[x, y, vx, vy, ...]` buffer in Wasm linear memory.
    pub fn particles_ptr(&self) -> *const f32 {
        self.state.as_ptr()
    }

    /// Total number of `f32` elements (`count * 4`) in the particle buffer.
    pub fn particles_len(&self) -> usize {
        self.count * STRIDE
    }

    /// Active particle count.
    pub fn count(&self) -> usize {
        self.count
    }

    /// Pointer to per-cell particle occupancy (`u16`, length `grid_cols * grid_rows`).
    pub fn grid_density_ptr(&self) -> *const u16 {
        self.cell_counts.as_ptr()
    }

    pub fn grid_cols(&self) -> usize {
        self.grid_cols
    }

    pub fn grid_rows(&self) -> usize {
        self.grid_rows
    }

    pub fn cell_size(&self) -> f32 {
        CELL_SIZE
    }

    /// Exact byte footprint of active Rust simulation vectors.
    pub fn sim_memory_bytes(&self) -> usize {
        (self.state.capacity() + self.sorted_state.capacity()) * core::mem::size_of::<f32>()
            + (self.cell_offsets.capacity()
                + self.cell_cursors.capacity()
                + self.particle_cells.capacity())
                * core::mem::size_of::<u32>()
            + self.cell_counts.capacity() * core::mem::size_of::<u16>()
    }

    /// Updates interactive pointer field (`mode`: `1` = Attractor, `-1` = Repulsor, `0` = Off).
    pub fn set_pointer(&mut self, x: f32, y: f32, mode: i8, radius: f32, strength: f32) {
        self.pointer_x = if x.is_finite() { x.clamp(0.0, self.width) } else { self.width * 0.5 };
        self.pointer_y = if y.is_finite() { y.clamp(0.0, self.height) } else { self.height * 0.5 };
        self.pointer_mode = mode.clamp(-1, 1);
        self.pointer_radius = if radius.is_finite() { radius.clamp(24.0, 2048.0) } else { 220.0 };
        self.pointer_strength = if strength.is_finite() { strength.clamp(0.1, 4.0) } else { 1.0 };
    }

    pub fn clear_pointer(&mut self) {
        self.pointer_mode = 0;
    }

    /// Resizes world bounds and spatial hash dimensions without discarding active particles.
    pub fn resize_world(&mut self, width: f32, height: f32) {
        let w = sanitize_world_dim(width);
        let h = sanitize_world_dim(height);
        if (w - self.width).abs() < 0.5 && (h - self.height).abs() < 0.5 {
            return;
        }

        let scale_x = w / self.width;
        let scale_y = h / self.height;
        self.width = w;
        self.height = h;

        for i in 0..self.count {
            let base = i * STRIDE;
            self.state[base] = (self.state[base] * scale_x).clamp(2.0, w - 2.0);
            self.state[base + 1] = (self.state[base + 1] * scale_y).clamp(2.0, h - 2.0);
        }

        self.sync_grid_dimensions();
        self.rebuild_spatial_grid();
    }

    /// Dynamically resizes particle count while keeping existing particle trajectories intact.
    pub fn set_count(&mut self, new_count: usize) {
        let target = new_count.clamp(1, MAX_PARTICLES);
        if target == self.count {
            return;
        }

        let old_count = self.count;
        self.count = target;
        self.state.resize(target * STRIDE, 0.0);
        self.sorted_state.resize(target * STRIDE, 0.0);
        self.particle_cells.resize(target, 0);

        if target > old_count {
            let mut rng = Rng32::new(self.seed.wrapping_add(old_count as u32 * 7919));
            for i in old_count..target {
                self.init_single_particle(i, &mut rng);
            }
        }

        self.rebuild_spatial_grid();
    }

    /// Switches physics preset, optionally re-forming initial positions/velocities.
    pub fn set_preset(&mut self, preset: u8, reinitialize: bool) {
        self.preset = preset.min(3);
        if reinitialize {
            self.seed_particles(self.seed);
            self.rebuild_spatial_grid();
        }
    }

    /// Resets particle field with a fresh seed.
    pub fn reset(&mut self, seed: u32) {
        self.seed = seed;
        self.sim_time = 0.0;
        self.seed_particles(seed);
        self.rebuild_spatial_grid();
    }

    /// Copies an external `[x, y, vx, vy, ...]` snapshot into linear memory so users
    /// can hot-swap between Pure JavaScript and Rust/Wasm mid-flight seamlessly.
    pub fn load_state(&mut self, snapshot: &[f32]) {
        let available_particles = snapshot.len() / STRIDE;
        if available_particles == 0 {
            return;
        }
        let target = available_particles.clamp(1, MAX_PARTICLES);
        if target != self.count {
            self.count = target;
            self.state.resize(target * STRIDE, 0.0);
            self.sorted_state.resize(target * STRIDE, 0.0);
            self.particle_cells.resize(target, 0);
        }
        let copy_len = target * STRIDE;
        self.state[..copy_len].copy_from_slice(&snapshot[..copy_len]);
        self.rebuild_spatial_grid();
    }

    /// Detonates a radial shockwave impulse centered at `(x, y)`.
    pub fn trigger_pulse(&mut self, x: f32, y: f32, impulse: f32) {
        let radius = (self.width.min(self.height) * 0.48).max(160.0);
        let r2_max = radius * radius;
        for i in 0..self.count {
            let base = i * STRIDE;
            let dx = self.state[base] - x;
            let dy = self.state[base + 1] - y;
            let d2 = dx * dx + dy * dy;
            if d2 < r2_max {
                let dist = (d2 + 16.0).sqrt();
                let falloff = 1.0 - (dist / radius);
                let kick = impulse * falloff;
                self.state[base + 2] += (dx / dist) * kick;
                self.state[base + 3] += (dy / dist) * kick;
            }
        }
    }

    /// Advances the simulation by `dt` seconds across `SUBSTEPS` zero-allocation passes.
    pub fn step(&mut self, dt: f32) {
        let frame_dt = dt.clamp(0.002, 0.034);
        let sub_dt = frame_dt / (SUBSTEPS as f32);
        let params = PresetParams::from_id(self.preset);

        for _ in 0..SUBSTEPS {
            self.sim_time += sub_dt;
            self.step_once(sub_dt, &params);
        }
    }
}

impl Simulation {
    fn sync_grid_dimensions(&mut self) {
        let cols = ((self.width / CELL_SIZE).ceil() as usize).max(1);
        let rows = ((self.height / CELL_SIZE).ceil() as usize).max(1);
        let num_cells = cols * rows;
        self.grid_cols = cols;
        self.grid_rows = rows;
        if self.cell_counts.len() != num_cells {
            self.cell_counts.resize(num_cells, 0);
            self.cell_offsets.resize(num_cells + 1, 0);
            self.cell_cursors.resize(num_cells, 0);
        }
    }

    /// Counting-sort spatial bin pass: packs particles belonging to the same 2D cell
    /// contiguously into `self.sorted_state` so 3x3 neighbor lookups stream sequentially
    /// through CPU L1 cache lines.
    fn rebuild_spatial_grid(&mut self) {
        let n = self.count;
        let cols = self.grid_cols;
        let num_cells = cols * self.grid_rows;
        let max_cx = (cols as isize) - 1;
        let max_cy = (self.grid_rows as isize) - 1;
        let inv_cell = 1.0 / CELL_SIZE;

        self.cell_counts.fill(0);

        for i in 0..n {
            let base = i * STRIDE;
            let px = self.state[base];
            let py = self.state[base + 1];
            let cx = ((px * inv_cell) as isize).clamp(0, max_cx) as usize;
            let cy = ((py * inv_cell) as isize).clamp(0, max_cy) as usize;
            let cell = cy * cols + cx;
            self.particle_cells[i] = cell as u32;
            self.cell_counts[cell] += 1;
        }

        let mut offset = 0_u32;
        for c in 0..num_cells {
            self.cell_offsets[c] = offset;
            self.cell_cursors[c] = offset;
            offset += self.cell_counts[c] as u32;
        }
        self.cell_offsets[num_cells] = offset;

        for i in 0..n {
            let cell = self.particle_cells[i] as usize;
            let dst_idx = self.cell_cursors[cell] as usize;
            self.cell_cursors[cell] = (dst_idx + 1) as u32;

            let src_base = i * STRIDE;
            let dst_base = dst_idx * STRIDE;
            self.sorted_state[dst_base] = self.state[src_base];
            self.sorted_state[dst_base + 1] = self.state[src_base + 1];
            self.sorted_state[dst_base + 2] = self.state[src_base + 2];
            self.sorted_state[dst_base + 3] = self.state[src_base + 3];
        }
    }

    fn seed_particles(&mut self, seed: u32) {
        let mut rng = Rng32::new(seed);
        for i in 0..self.count {
            self.init_single_particle(i, &mut rng);
        }
    }

    fn init_single_particle(&mut self, i: usize, rng: &mut Rng32) {
        let base = i * STRIDE;
        let w = self.width;
        let h = self.height;
        let cx = w * 0.5;
        let cy = h * 0.5;

        match self.preset {
            1 => {
                let max_r = w.min(h) * 0.44;
                let u = rng.next_f32();
                let r = 10.0 + max_r * u.sqrt();
                let theta = rng.range(0.0, core::f32::consts::TAU);
                let cos_t = theta.cos();
                let sin_t = theta.sin();

                let px = (cx + r * cos_t).clamp(4.0, w - 4.0);
                let py = (cy + r * sin_t).clamp(4.0, h - 4.0);

                let v_orb = (150.0 * r / (r * r + 56.0 * 56.0).sqrt()) * rng.range(0.92, 1.08);
                self.state[base] = px;
                self.state[base + 1] = py;
                self.state[base + 2] = -sin_t * v_orb;
                self.state[base + 3] = cos_t * v_orb;
            }
            2 => {
                self.state[base] = rng.range(20.0, w - 20.0);
                self.state[base + 1] = rng.range(20.0, h - 20.0);
                let angle = rng.range(0.0, core::f32::consts::TAU);
                let speed = rng.range(12.0, 48.0);
                self.state[base] = self.state[base].clamp(4.0, w - 4.0);
                self.state[base + 2] = angle.cos() * speed;
                self.state[base + 3] = angle.sin() * speed;
            }
            3 => {
                let py = rng.range(18.0, h - 18.0);
                let px = rng.range(4.0, w - 4.0);
                let band = (py / h) - 0.5;
                let dir = if band.abs() < 0.22 { 1.0 } else { -1.0 };
                let speed = rng.range(105.0, 165.0);
                self.state[base] = px;
                self.state[base + 1] = py;
                self.state[base + 2] = dir * speed;
                self.state[base + 3] = rng.range(-24.0, 24.0);
            }
            _ => {
                let cluster = (i % 5) as f32;
                let anchor_angle = cluster * (core::f32::consts::TAU / 5.0) + 0.4;
                let spread = w.min(h) * 0.26;
                let ax = cx + anchor_angle.cos() * spread * 0.65;
                let ay = cy + anchor_angle.sin() * spread * 0.65;

                let jitter_r = spread * rng.next_f32().sqrt();
                let jitter_a = rng.range(0.0, core::f32::consts::TAU);
                let px = (ax + jitter_r * jitter_a.cos()).clamp(12.0, w - 12.0);
                let py = (ay + jitter_r * jitter_a.sin()).clamp(12.0, h - 12.0);

                let heading = anchor_angle + core::f32::consts::FRAC_PI_2 + rng.range(-0.35, 0.35);
                let speed = rng.range(95.0, 155.0);
                self.state[base] = px;
                self.state[base + 1] = py;
                self.state[base + 2] = heading.cos() * speed;
                self.state[base + 3] = heading.sin() * speed;
            }
        }
    }

    fn step_once(&mut self, dt: f32, params: &PresetParams) {
        self.rebuild_spatial_grid();

        let n = self.count;
        let w = self.width;
        let h = self.height;
        let half_w = w * 0.5;
        let half_h = h * 0.5;

        let cols = self.grid_cols;
        let rows = self.grid_rows;
        let max_cx = (cols as isize) - 1;
        let max_cy = (rows as isize) - 1;
        let inv_cell = 1.0 / CELL_SIZE;

        let perc_r2 = params.perception_r * params.perception_r;
        let sep_r = params.sep_r;
        let sep_r2 = sep_r * sep_r;
        let inv_sep_r = 1.0 / sep_r;

        let ptr_mode = self.pointer_mode;
        let ptr_x = self.pointer_x;
        let ptr_y = self.pointer_y;
        let ptr_r = self.pointer_radius;
        let ptr_strength = self.pointer_strength;

        let margin = 46.0_f32;
        let inv_margin = 1.0 / margin;
        let turn_accel = 420.0_f32;

        let sorted = &self.sorted_state[..n * STRIDE];
        let out = &mut self.state[..n * STRIDE];
        let offsets = &self.cell_offsets;

        // Iterate particles in cell-sorted order: consecutive outer iterations share the
        // exact same 3x3 neighbor slices, keeping them hot in L1 data cache!
        for i in 0..n {
            let base = i * STRIDE;
            let px = sorted[base];
            let py = sorted[base + 1];
            let mut vx = sorted[base + 2];
            let mut vy = sorted[base + 3];

            let cx = ((px * inv_cell) as isize).clamp(0, max_cx);
            let cy = ((py * inv_cell) as isize).clamp(0, max_cy);

            let mut sep_x = 0.0_f32;
            let mut sep_y = 0.0_f32;
            let mut ali_x = 0.0_f32;
            let mut ali_y = 0.0_f32;
            let mut coh_x = 0.0_f32;
            let mut coh_y = 0.0_f32;
            let mut neighbors = 0_usize;

            let y_start = (cy - 1).max(0) as usize;
            let y_end = (cy + 1).min(max_cy) as usize;
            let x_start = (cx - 1).max(0) as usize;
            let x_end = (cx + 1).min(max_cx) as usize;

            'grid: for ny_cell in y_start..=y_end {
                let row_offset = ny_cell * cols;
                for nx_cell in x_start..=x_end {
                    let cell = row_offset + nx_cell;
                    let cell_start = offsets[cell] as usize;
                    let cell_end = offsets[cell + 1] as usize;
                    let cell_len = cell_end - cell_start;
                    if cell_len == 0 {
                        continue;
                    }

                    let (k_start, k_end) = if cell_len <= MAX_PER_CELL {
                        (cell_start, cell_end)
                    } else {
                        let shift = i % (cell_len - MAX_PER_CELL + 1);
                        let s = cell_start + shift;
                        (s, s + MAX_PER_CELL)
                    };

                    for k in k_start..k_end {
                        if k == i {
                            continue;
                        }

                        let k_base = k * STRIDE;
                        let ox = sorted[k_base];
                        let oy = sorted[k_base + 1];
                        let dx = ox - px;
                        let dy = oy - py;
                        let d2 = dx * dx + dy * dy;

                        if d2 > 1e-5 && d2 < perc_r2 {
                            coh_x += ox;
                            coh_y += oy;
                            ali_x += sorted[k_base + 2];
                            ali_y += sorted[k_base + 3];

                            if d2 < sep_r2 {
                                let d = d2.sqrt();
                                let factor = (sep_r - d) * inv_sep_r / d;
                                sep_x -= dx * factor;
                                sep_y -= dy * factor;
                            }

                            neighbors += 1;
                            if neighbors >= MAX_NEIGHBORS {
                                break 'grid;
                            }
                        }
                    }
                }
            }

            let mut ax = sep_x * params.sep_w;
            let mut ay = sep_y * params.sep_w;

            if neighbors > 0 {
                let inv_n = 1.0 / (neighbors as f32);
                ax += (ali_x * inv_n - vx) * params.ali_w;
                ay += (ali_y * inv_n - vy) * params.ali_w;
                ax += (coh_x * inv_n - px) * params.coh_w;
                ay += (coh_y * inv_n - py) * params.coh_w;
            }

            if params.halo_v0_sq > 0.0 || params.central_swirl > 0.0 {
                let cdx = half_w - px;
                let cdy = half_h - py;
                let r2 = cdx * cdx + cdy * cdy;
                let g_scale = params.halo_v0_sq / (r2 + params.halo_core_sq);
                ax += cdx * g_scale;
                ay += cdy * g_scale;

                if params.central_swirl > 0.0 {
                    let inv_r = 1.0 / (r2 + 64.0).sqrt();
                    ax += -cdy * inv_r * params.central_swirl;
                    ay += cdx * inv_r * params.central_swirl;
                }
            }

            if params.jet_shear > 0.0 {
                let norm_y = (py / h) - 0.5;
                let target_vx = if norm_y.abs() < 0.22 {
                    params.jet_shear
                } else {
                    -params.jet_shear
                };
                ax += (target_vx - vx) * 1.35;
            }

            if params.thermal_wave > 0.0 {
                let phase_x = py * 0.025 + self.sim_time * 2.2;
                let phase_y = px * 0.025 - self.sim_time * 1.8;
                ax += phase_x.sin() * params.thermal_wave;
                ay += phase_y.cos() * params.thermal_wave;
            }

            if ptr_mode != 0 {
                let pdx = ptr_x - px;
                let pdy = ptr_y - py;
                let pd2 = pdx * pdx + pdy * pdy;

                if ptr_mode > 0 {
                    let reach = ptr_r * 1.65;
                    if pd2 < reach * reach {
                        let dist = (pd2 + 25.0).sqrt();
                        let falloff = 1.0 - (dist / reach);
                        let pull = 640.0 * ptr_strength * (0.32 + 0.68 * falloff);
                        let swirl = 270.0 * ptr_strength * falloff;
                        let inv_d = 1.0 / dist;
                        ax += (pdx * pull - pdy * swirl) * inv_d;
                        ay += (pdy * pull + pdx * swirl) * inv_d;
                    }
                } else if pd2 < ptr_r * ptr_r {
                    let dist = (pd2 + 12.0).sqrt();
                    let falloff = 1.0 - (dist / ptr_r);
                    let push = 1200.0 * ptr_strength * falloff * falloff / dist;
                    ax -= pdx * push;
                    ay -= pdy * push;
                }
            }

            if !params.wrap_x {
                if px < margin {
                    ax += (margin - px) * inv_margin * turn_accel;
                } else if px > w - margin {
                    ax -= (px - (w - margin)) * inv_margin * turn_accel;
                }
            }
            if py < margin {
                ay += (margin - py) * inv_margin * turn_accel;
            } else if py > h - margin {
                ay -= (py - (h - margin)) * inv_margin * turn_accel;
            }

            vx = (vx + ax * dt) * params.drag;
            vy = (vy + ay * dt) * params.drag;

            let speed2 = vx * vx + vy * vy;
            let max_s = params.max_speed;
            let min_s = params.min_speed;
            if speed2 > max_s * max_s {
                let scale = max_s / speed2.sqrt();
                vx *= scale;
                vy *= scale;
            } else if speed2 > 1e-6 && speed2 < min_s * min_s {
                let scale = min_s / speed2.sqrt();
                vx *= scale;
                vy *= scale;
            }

            let mut nx = px + vx * dt;
            let mut ny = py + vy * dt;

            if params.wrap_x {
                if nx < 0.0 {
                    nx += w;
                } else if nx >= w {
                    nx -= w;
                }
            } else if nx < 2.0 {
                nx = 2.0;
                vx = vx.abs() * 0.78;
            } else if nx > w - 2.0 {
                nx = w - 2.0;
                vx = -vx.abs() * 0.78;
            }

            if ny < 2.0 {
                ny = 2.0;
                vy = vy.abs() * 0.78;
            } else if ny > h - 2.0 {
                ny = h - 2.0;
                vy = -vy.abs() * 0.78;
            }

            out[base] = nx;
            out[base + 1] = ny;
            out[base + 2] = vx;
            out[base + 3] = vy;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn initializes_and_steps_all_presets_without_nan() {
        for preset in 0..=3 {
            let mut sim = Simulation::new(2_500, 800.0, 520.0, preset, 42);
            assert_eq!(sim.count(), 2_500);
            assert_eq!(sim.particles_len(), 10_000);

            sim.set_pointer(400.0, 260.0, 1, 220.0, 1.2);
            for _ in 0..10 {
                sim.step(0.016);
            }
            sim.set_pointer(400.0, 260.0, -1, 200.0, 1.5);
            for _ in 0..5 {
                sim.step(0.016);
            }

            let slice =
                unsafe { core::slice::from_raw_parts(sim.particles_ptr(), sim.particles_len()) };
            for (idx, val) in slice.iter().enumerate() {
                assert!(
                    val.is_finite(),
                    "Non-finite value at index {idx} in preset {preset}"
                );
            }
        }
    }

    #[test]
    fn dynamic_resize_and_state_hotswap_preserve_invariants() {
        let mut sim = Simulation::new(1_000, 640.0, 480.0, 0, 99);
        sim.step(0.016);
        sim.set_count(5_000);
        assert_eq!(sim.count(), 5_000);
        assert_eq!(sim.particles_len(), 20_000);

        sim.resize_world(960.0, 600.0);
        sim.trigger_pulse(480.0, 300.0, 120.0);
        sim.step(0.016);

        let snapshot = vec![100.0, 120.0, 45.0, -30.0, 200.0, 240.0, -25.0, 60.0];
        sim.load_state(&snapshot);
        assert_eq!(sim.count(), 2);
        let slice =
            unsafe { core::slice::from_raw_parts(sim.particles_ptr(), sim.particles_len()) };
        assert_eq!(slice, &snapshot[..]);
    }
}
