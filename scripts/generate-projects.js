const fs = require('fs');
const path = require('path');

const projectsDir = path.join(__dirname, '../projects');
const outputFile = path.join(__dirname, '../host-app/app/data/projects.gen.ts');

function generate() {
  const projects = [];
  const folders = fs.readdirSync(projectsDir);

  folders.forEach(folder => {
    const configPath = path.join(projectsDir, folder, 'project.json');
    if (fs.existsSync(configPath)) {
      const config = JSON.parse(fs.readFileSync(configPath, 'utf-8'));
      projects.push({
        slug: folder,
        ...config
      });
    }
  });

  const content = `// AUTOMATICALLY GENERATED FILE - DO NOT EDIT MANUALLY
export const projects = ${JSON.stringify(projects, null, 2)} as const;

export type Project = typeof projects[number];
`;

  fs.writeFileSync(outputFile, content);
  console.log(`✅ Generated manifest for ${projects.length} projects.`);
}

generate();
