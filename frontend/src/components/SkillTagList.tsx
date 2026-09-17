type Props = {
  title: string
  skills: string[]
  // matched: kỹ năng ứng viên đã có. missing: kỹ năng còn thiếu.
  variant: 'matched' | 'missing'
}

const VARIANT_CLASS_NAMES = {
  matched: 'bg-green-50 text-green-800',
  missing: 'bg-amber-50 text-amber-800',
}

// Hiển thị một nhóm kỹ năng dạng thẻ tròn.
function SkillTagList({ title, skills, variant }: Props) {
  if (skills.length === 0) {
    return null
  }

  return (
    <section>
      <h3 className="text-sm font-semibold text-slate-700">
        {title} ({skills.length})
      </h3>
      <ul className="mt-2 flex flex-wrap gap-2">
        {skills.map((skill) => (
          <li
            key={skill}
            className={`rounded-full px-3 py-1 text-xs font-semibold ${VARIANT_CLASS_NAMES[variant]}`}
          >
            {skill}
          </li>
        ))}
      </ul>
    </section>
  )
}

export default SkillTagList
